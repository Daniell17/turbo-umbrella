import { Module } from '@nestjs/common';
import { PrismaModule } from '../../common/prisma/prisma.module';
import { OrganizationsController, OrganizationsApiKeyController } from './organizations.controller';
import { OrganizationsService } from './organizations.service';
import { ApiKeyGuard } from '../../common/guards/api-key.guard';

@Module({
  imports: [PrismaModule],
  controllers: [OrganizationsController, OrganizationsApiKeyController],
  providers: [OrganizationsService, ApiKeyGuard],
  exports: [OrganizationsService, ApiKeyGuard],
})
export class OrganizationsModule {}
