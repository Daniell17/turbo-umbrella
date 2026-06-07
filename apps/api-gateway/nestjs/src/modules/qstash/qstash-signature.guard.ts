import {
  CanActivate,
  ExecutionContext,
  Injectable,
  UnauthorizedException,
} from '@nestjs/common';
import { Request } from 'express';
import { QStashService } from './qstash.service';

@Injectable()
export class QStashSignatureGuard implements CanActivate {
  constructor(private readonly qstash: QStashService) {}

  async canActivate(context: ExecutionContext): Promise<boolean> {
    const request = context.switchToHttp().getRequest<Request & { rawBody?: Buffer }>();
    const signature = request.headers['upstash-signature'] as string | undefined;

    const body =
      request.rawBody?.toString('utf8') ??
      (typeof request.body === 'string' ? request.body : JSON.stringify(request.body ?? {}));

    const protocol = request.headers['x-forwarded-proto'] ?? request.protocol;
    const host = request.headers['x-forwarded-host'] ?? request.get('host');
    const url = `${protocol}://${host}${request.originalUrl}`;

    try {
      await this.qstash.verifyWebhook(signature, body, url);
      return true;
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      throw new UnauthorizedException(`Invalid QStash signature: ${message}`);
    }
  }
}
