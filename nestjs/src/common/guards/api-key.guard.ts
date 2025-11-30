import { Injectable, CanActivate, ExecutionContext, UnauthorizedException } from '@nestjs/common';
import { Reflector } from '@nestjs/core';
import { Request } from 'express';
import { API_KEY_REQUIRED } from '../decorators/api-key.decorator';
import { PrismaService } from '../prisma/prisma.service';

@Injectable()
export class ApiKeyGuard implements CanActivate {
  constructor(
    private reflector: Reflector,
    private prisma: PrismaService,
  ) {}

  async canActivate(context: ExecutionContext): Promise<boolean> {
    const isRequired = this.reflector.getAllAndOverride<boolean>(API_KEY_REQUIRED, [
      context.getHandler(),
      context.getClass(),
    ]);

    if (!isRequired) {
      return true;
    }

    const request = context.switchToHttp().getRequest<Request>();
    const apiKey = request.headers['x-api-key'] as string;

    if (!apiKey) {
      throw new UnauthorizedException('API key is required');
    }

    const settings = await this.prisma.userSettings.findMany({
      where: {
        apiSettings: {
          path: ['apiKey'],
          equals: apiKey,
        },
      },
      include: {
        user: true,
      },
    });

    const setting = settings.find((s) => {
      const apiSettings = s.apiSettings as any;
      return apiSettings?.apiKey === apiKey && apiSettings?.apiKeyEnabled === true;
    });

    if (!setting || !setting.user) {
      throw new UnauthorizedException('Invalid API key');
    }

    request.user = setting.user;
    return true;
  }
}

