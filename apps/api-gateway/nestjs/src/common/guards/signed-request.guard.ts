import { Injectable, CanActivate, ExecutionContext, UnauthorizedException, SetMetadata } from '@nestjs/common';
import { Reflector } from '@nestjs/core';
import { Request } from 'express';
import { RequestSigningUtil } from '../utils/request-signing.util';
import { ConfigService } from '@nestjs/config';

export const REQUIRE_SIGNATURE = 'requireSignature';
export const RequireSignature = () => SetMetadata(REQUIRE_SIGNATURE, true);

@Injectable()
export class SignedRequestGuard implements CanActivate {
  constructor(
    private reflector: Reflector,
    private configService: ConfigService,
  ) {}

  canActivate(context: ExecutionContext): boolean {
    const isRequired = this.reflector.getAllAndOverride<boolean>(REQUIRE_SIGNATURE, [
      context.getHandler(),
      context.getClass(),
    ]);

    if (!isRequired) {
      return true;
    }

    const request = context.switchToHttp().getRequest<Request>();
    const signature = request.headers['x-signature'] as string;
    const timestamp = parseInt(request.headers['x-timestamp'] as string, 10);

    if (!signature || !timestamp) {
      throw new UnauthorizedException('Request signature and timestamp are required');
    }

    const secret = this.configService.get<string>('REQUEST_SIGNING_SECRET');
    if (!secret) {
      throw new UnauthorizedException('Request signing is not configured');
    }
    const method = request.method;
    const path = request.path;
    const body = request.body;

    const isValid = RequestSigningUtil.verifyRequest(
      method,
      path,
      body,
      signature,
      secret,
      timestamp,
    );

    if (!isValid) {
      throw new UnauthorizedException('Invalid request signature');
    }

    return true;
  }
}

