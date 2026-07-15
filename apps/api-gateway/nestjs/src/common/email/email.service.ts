import { Injectable, Logger } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';

export type EmailDeliveryResult = {
  sent: boolean;
  provider: 'resend' | 'smtp' | 'none';
  messageId?: string;
  error?: string;
};

@Injectable()
export class EmailService {
  private readonly logger = new Logger(EmailService.name);

  constructor(private readonly config: ConfigService) {}

  isConfigured(): boolean {
    return Boolean(this.getResendKey() || this.getSmtpUrl());
  }

  async send(options: {
    to: string;
    subject: string;
    text: string;
    html?: string;
  }): Promise<EmailDeliveryResult> {
    const resendKey = this.getResendKey();
    if (resendKey) {
      return this.sendViaResend(resendKey, options);
    }

    const smtpUrl = this.getSmtpUrl();
    if (smtpUrl) {
      return this.sendViaSmtp(smtpUrl, options);
    }

    this.logger.debug(`Email not configured; skipped send to ${options.to}`);
    return { sent: false, provider: 'none' };
  }

  private getResendKey(): string | undefined {
    return (
      this.config.get<string>('email.resendApiKey') ||
      process.env.RESEND_API_KEY ||
      undefined
    );
  }

  private getSmtpUrl(): string | undefined {
    return (
      this.config.get<string>('email.smtpUrl') ||
      process.env.SMTP_URL ||
      undefined
    );
  }

  private getFrom(): string {
    return (
      this.config.get<string>('email.from') ||
      process.env.EMAIL_FROM ||
      'Football Analysis <onboarding@resend.dev>'
    );
  }

  private async sendViaResend(
    apiKey: string,
    options: { to: string; subject: string; text: string; html?: string },
  ): Promise<EmailDeliveryResult> {
    try {
      const response = await fetch('https://api.resend.com/emails', {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${apiKey}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          from: this.getFrom(),
          to: [options.to],
          subject: options.subject,
          text: options.text,
          html: options.html ?? `<pre>${options.text}</pre>`,
        }),
      });
      const body = (await response.json().catch(() => ({}))) as {
        id?: string;
        message?: string;
      };
      if (!response.ok) {
        const error = body.message || `Resend HTTP ${response.status}`;
        this.logger.warn(`Resend send failed: ${error}`);
        return { sent: false, provider: 'resend', error };
      }
      return { sent: true, provider: 'resend', messageId: body.id };
    } catch (err) {
      const error = err instanceof Error ? err.message : String(err);
      this.logger.warn(`Resend send error: ${error}`);
      return { sent: false, provider: 'resend', error };
    }
  }

  private async sendViaSmtp(
    smtpUrl: string,
    options: { to: string; subject: string; text: string; html?: string },
  ): Promise<EmailDeliveryResult> {
    try {
      // Avoid static import so nodemailer stays an optional peer dependency.
      const dynamicImport = new Function(
        'specifier',
        'return import(specifier)',
      ) as (specifier: string) => Promise<{
        createTransport: (url: string) => {
          sendMail: (mail: Record<string, unknown>) => Promise<{ messageId?: string }>;
        };
      }>;
      const nodemailer = await dynamicImport('nodemailer');
      const transporter = nodemailer.createTransport(smtpUrl);
      const info = await transporter.sendMail({
        from: this.getFrom(),
        to: options.to,
        subject: options.subject,
        text: options.text,
        html: options.html,
      });
      return {
        sent: true,
        provider: 'smtp',
        messageId: info.messageId,
      };
    } catch (err) {
      const error = err instanceof Error ? err.message : String(err);
      this.logger.warn(
        `SMTP send failed (install nodemailer if using SMTP_URL): ${error}`,
      );
      return { sent: false, provider: 'smtp', error };
    }
  }
}
