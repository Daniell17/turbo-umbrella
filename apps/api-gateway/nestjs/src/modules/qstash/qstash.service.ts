import { Injectable, Logger } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { Client, Receiver } from '@upstash/qstash';

export type QStashPublishOptions = {
  delay?: number;
  retries?: number;
  deduplicationId?: string;
};

type SigningKeys = { current: string; next: string };

@Injectable()
export class QStashService {
  private readonly logger = new Logger(QStashService.name);
  private client: Client | null = null;
  private receiver: Receiver | null = null;
  private fetchedSigningKeys: SigningKeys | null = null;

  constructor(private readonly configService: ConfigService) {}

  isEnabled(): boolean {
    return (
      this.configService.get<boolean>('qstash.enabled') !== false &&
      Boolean(this.configService.get<string>('qstash.token'))
    );
  }

  private getToken(): string {
    const token = this.configService.get<string>('qstash.token');
    if (!token) {
      throw new Error('QSTASH_TOKEN is not configured');
    }
    return token;
  }

  private getBaseUrl(): string {
    return (
      this.configService.get<string>('qstash.url') ??
      process.env.QSTASH_URL ??
      'https://qstash.upstash.io'
    ).replace(/\/$/, '');
  }

  private getClient(): Client {
    if (!this.client) {
      this.client = new Client({
        token: this.getToken(),
        baseUrl: this.getBaseUrl(),
      });
    }
    return this.client;
  }

  /** Fetch signing keys from QStash API when not present in env. */
  async fetchSigningKeys(): Promise<SigningKeys> {
    const response = await fetch(`${this.getBaseUrl()}/v2/keys`, {
      headers: { Authorization: `Bearer ${this.getToken()}` },
    });

    const payload = (await response.json()) as SigningKeys & { error?: string };
    if (!response.ok) {
      throw new Error(payload.error ?? `QStash keys API returned ${response.status}`);
    }

    if (!payload.current || !payload.next) {
      throw new Error('QStash keys API returned an incomplete payload');
    }

    return { current: payload.current, next: payload.next };
  }

  async ensureSigningKeys(): Promise<SigningKeys | null> {
    const fromEnv = this.resolveSigningKeysFromEnv();
    if (fromEnv) {
      return fromEnv;
    }

    if (this.fetchedSigningKeys) {
      return this.fetchedSigningKeys;
    }

    const keys = await this.fetchSigningKeys();
    this.fetchedSigningKeys = keys;
    this.receiver = null;
    this.logger.log('Loaded QStash signing keys from Upstash API');
    return keys;
  }

  private resolveSigningKeysFromEnv(): SigningKeys | null {
    const current = this.configService.get<string>('qstash.currentSigningKey');
    const next = this.configService.get<string>('qstash.nextSigningKey');
    if (current && next) {
      return { current, next };
    }
    return null;
  }

  private async getSigningKeys(): Promise<SigningKeys> {
    const keys = (await this.ensureSigningKeys()) ?? this.resolveSigningKeysFromEnv();
    if (!keys) {
      throw new Error(
        'QStash signing keys unavailable — set QSTASH_CURRENT_SIGNING_KEY / QSTASH_NEXT_SIGNING_KEY or use a valid QSTASH_TOKEN',
      );
    }
    return keys;
  }

  getCallbackUrl(path: string): string {
    const base = this.resolveCallbackBaseUrl();
    if (!base) {
      throw new Error(
        'QSTASH_CALLBACK_BASE_URL is not configured (public URL + API prefix, e.g. https://api.example.com/api/v1)',
      );
    }
    const normalizedBase = base.replace(/\/$/, '');
    const normalizedPath = path.startsWith('/') ? path : `/${path}`;
    return `${normalizedBase}${normalizedPath}`;
  }

  resolveCallbackBaseUrl(): string | undefined {
    const explicit =
      this.configService.get<string>('qstash.callbackBaseUrl') ||
      process.env.QSTASH_CALLBACK_BASE_URL ||
      process.env.PUBLIC_API_URL;
    if (explicit) {
      return explicit.replace(/\/$/, '');
    }

    const port = this.configService.get<number>('port') ?? 3000;
    const apiPrefix = this.configService.get<string>('apiPrefix') ?? 'api/v1';
    if (this.configService.get<string>('nodeEnv') === 'development') {
      return `http://localhost:${port}/${apiPrefix.replace(/^\//, '')}`;
    }

    return undefined;
  }

  async publishJson<T extends Record<string, unknown>>(
    path: string,
    body: T,
    options?: QStashPublishOptions,
  ) {
    const url = this.getCallbackUrl(path);
    const retries =
      options?.retries ?? this.configService.get<number>('qstash.defaultRetries') ?? 3;

    this.logger.log(`Publishing QStash job → ${url}`);

    return this.getClient().publishJSON({
      url,
      body,
      retries,
      ...(options?.delay != null ? { delay: options.delay } : {}),
      ...(options?.deduplicationId ? { deduplicationId: options.deduplicationId } : {}),
    });
  }

  async verifyWebhook(signature: string | undefined, body: string, url: string): Promise<void> {
    if (this.configService.get<boolean>('qstash.verifySignature') === false) {
      this.logger.warn('QStash signature verification disabled (QSTASH_VERIFY_SIGNATURE=false)');
      return;
    }

    if (!signature) {
      throw new Error('Missing Upstash-Signature header');
    }

    const { current, next } = await this.getSigningKeys();

    if (!this.receiver) {
      this.receiver = new Receiver({
        currentSigningKey: current,
        nextSigningKey: next,
      });
    }

    await this.receiver.verify({ signature, body, url });
  }

  async upsertUnderstatSchedule(cron: string, body: Record<string, unknown>) {
    const destination = this.getCallbackUrl('/understat/jobs/run');
    const client = this.getClient();

    const existing = await client.schedules.list();
    const match = existing.find((s) => s.destination === destination);

    if (match) {
      await client.schedules.delete(match.scheduleId);
      this.logger.log(`Removed existing QStash schedule ${match.scheduleId}`);
    }

    const created = await client.schedules.create({
      destination,
      cron,
      body: JSON.stringify(body),
    });

    this.logger.log(`Created QStash schedule ${created.scheduleId} (${cron})`);
    return created;
  }

  async listSchedules() {
    return this.getClient().schedules.list();
  }
}
