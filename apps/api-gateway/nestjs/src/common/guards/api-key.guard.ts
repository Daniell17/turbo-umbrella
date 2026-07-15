import {
  CanActivate,
  ExecutionContext,
  Injectable,
  UnauthorizedException,
} from '@nestjs/common';
import { OrganizationsService } from '../../modules/organizations/organizations.service';

/**
 * Stub guard: authenticates via `X-API-Key` header with SHA-256 hash compare.
 * Does not replace JwtAuthGuard — compose on routes that should accept API keys.
 */
@Injectable()
export class ApiKeyGuard implements CanActivate {
  constructor(private readonly organizationsService: OrganizationsService) {}

  async canActivate(context: ExecutionContext): Promise<boolean> {
    const request = context.switchToHttp().getRequest();
    const rawKey =
      request.headers['x-api-key'] ||
      request.headers['X-API-Key'] ||
      (typeof request.headers['authorization'] === 'string' &&
      request.headers['authorization'].toLowerCase().startsWith('apikey ')
        ? request.headers['authorization'].slice(7).trim()
        : null);

    if (!rawKey || typeof rawKey !== 'string') {
      throw new UnauthorizedException('Missing X-API-Key header');
    }

    const validated = await this.organizationsService.validateRawApiKey(rawKey.trim());
    if (!validated) {
      throw new UnauthorizedException('Invalid or revoked API key');
    }

    request.apiKey = validated;
    request.organizationId = validated.organizationId;
    return true;
  }
}
