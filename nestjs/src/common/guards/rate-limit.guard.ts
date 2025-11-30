import {
  Injectable,
  CanActivate,
  ExecutionContext,
  HttpException,
  HttpStatus,
} from '@nestjs/common';
import { Reflector } from '@nestjs/core';
import { ThrottlerGuard } from '@nestjs/throttler';
import { Request } from 'express';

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

  canActivate(context: ExecutionContext): boolean {
    const request = context.switchToHttp().getRequest<Request>();
    const apiKey = request.headers['x-api-key'] as string;

    if (!apiKey) {
      return true;
    }

    const now = Date.now();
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
