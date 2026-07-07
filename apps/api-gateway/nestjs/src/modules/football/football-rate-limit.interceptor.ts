import {
  CallHandler,
  ExecutionContext,
  Injectable,
  NestInterceptor,
} from '@nestjs/common';
import { Observable, tap } from 'rxjs';
import { Response } from 'express';
import { FootballService } from './football.service';

const GATEWAY_LIMIT = 100;
const GATEWAY_WINDOW_MS = 60_000;
const gatewayCounts = new Map<string, { count: number; resetAt: number }>();

@Injectable()
export class FootballRateLimitInterceptor implements NestInterceptor {
  constructor(private readonly footballService: FootballService) {}

  intercept(context: ExecutionContext, next: CallHandler): Observable<unknown> {
    const res = context.switchToHttp().getResponse<Response>();
    const req = context.switchToHttp().getRequest<{ ip?: string }>();
    const clientKey = req.ip ?? 'anonymous';
    const now = Date.now();

    let gateway = gatewayCounts.get(clientKey);
    if (!gateway || now >= gateway.resetAt) {
      gateway = { count: 0, resetAt: now + GATEWAY_WINDOW_MS };
      gatewayCounts.set(clientKey, gateway);
    }
    gateway.count += 1;

    const upstream = this.footballService.getUpstreamRateLimitStatus();

    res.setHeader('X-RateLimit-Limit', String(GATEWAY_LIMIT));
    res.setHeader(
      'X-RateLimit-Remaining',
      String(Math.max(0, GATEWAY_LIMIT - gateway.count)),
    );
    res.setHeader('X-RateLimit-Reset', String(Math.ceil(gateway.resetAt / 1000)));
    res.setHeader('X-Football-Api-Limit', String(upstream.limit));
    res.setHeader('X-Football-Api-Remaining', String(upstream.remaining));
    res.setHeader('X-Football-Api-Reset', String(upstream.reset));

    return next.handle().pipe(tap(() => undefined));
  }
}
