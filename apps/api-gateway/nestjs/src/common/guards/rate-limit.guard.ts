import {
  Injectable,
  CanActivate,
  ExecutionContext,
  HttpException,
  HttpStatus,
  Inject,
  Optional,
} from '@nestjs/common';
import { ThrottlerGuard } from '@nestjs/throttler';
import { Request } from 'express';
import { CACHE_MANAGER } from '@nestjs/cache-manager';
import { Cache } from 'cache-manager';

@Injectable()
export class UserRateLimitGuard extends ThrottlerGuard {
  protected async getTracker(req: Record<string, any>): Promise<string> {
    return req.user?.id || req.ip || 'anonymous';
  }
}

@Injectable()
export class ApiKeyRateLimitGuard implements CanActivate {
  private readonly rateLimitMap = new Map<
    string,
    { count: number; resetAt: number }
  >();
  private readonly maxRequests = 1000;
  private readonly windowMs = 60000;

  constructor(
    @Optional() @Inject(CACHE_MANAGER) private readonly cache?: Cache,
  ) {}

  async canActivate(context: ExecutionContext): Promise<boolean> {
    const request = context.switchToHttp().getRequest<Request>();
    const apiKey = request.headers['x-api-key'] as string;

    if (!apiKey) {
      return true;
    }

    const now = Date.now();
    const cacheKey = `rate:api-key:${apiKey}`;

    try {
      if (this.cache) {
        const entry = await this.cache.get<{ count: number; resetAt: number }>(
          cacheKey,
        );
        if (entry && now < entry.resetAt) {
          if (entry.count >= this.maxRequests) {
            throw new HttpException(
              'API rate limit exceeded. Please try again later.',
              HttpStatus.TOO_MANY_REQUESTS,
            );
          }
          entry.count += 1;
          await this.cache.set(cacheKey, entry, entry.resetAt - now);
          return true;
        }
        const fresh = { count: 1, resetAt: now + this.windowMs };
        await this.cache.set(cacheKey, fresh, this.windowMs);
        return true;
      }
    } catch (err) {
      if (err instanceof HttpException) throw err;
      // fall through to memory
    }

    const limit = this.rateLimitMap.get(apiKey);
    if (limit) {
      if (now < limit.resetAt) {
        if (limit.count >= this.maxRequests) {
          throw new HttpException(
            'API rate limit exceeded. Please try again later.',
            HttpStatus.TOO_MANY_REQUESTS,
          );
        }
        limit.count += 1;
      } else {
        limit.count = 1;
        limit.resetAt = now + this.windowMs;
      }
    } else {
      this.rateLimitMap.set(apiKey, { count: 1, resetAt: now + this.windowMs });
    }

    return true;
  }
}
