import {
  CallHandler,
  HttpException,
  HttpStatus,
  ExecutionContext,
  Injectable,
  NestInterceptor,
} from '@nestjs/common';
import { Observable } from 'rxjs';
import { tap } from 'rxjs/operators';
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
    const req = context.switchToHttp().getRequest<{ ip?: string; method?: string }>();
    const cacheGet = (req.method ?? 'GET').toUpperCase() === 'GET';
    const clientKey = req.ip ?? 'anonymous';
    const now = Date.now();

    // Drop expired windows so the map cannot grow without bound.
    if (gatewayCounts.size > 5_000) {
      for (const [k, v] of gatewayCounts) if (now >= v.resetAt) gatewayCounts.delete(k);
    }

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

    // The limit was advertised but never enforced; reject once the window is used up.
    if (gateway.count > GATEWAY_LIMIT) {
      const retryAfter = Math.max(1, Math.ceil((gateway.resetAt - now) / 1000));
      res.setHeader('Retry-After', String(retryAfter));
      throw new HttpException({ statusCode: 429, message: 'Too many requests. Slow down.', retryAfter }, HttpStatus.TOO_MANY_REQUESTS);
    }

    return next.handle().pipe(
      tap(() => {
        if (cacheGet && !res.headersSent && !res.getHeader('Cache-Control')) {
          res.setHeader('Cache-Control', 'public, max-age=30, stale-while-revalidate=60');
        }
      }),
    );
  }
}
