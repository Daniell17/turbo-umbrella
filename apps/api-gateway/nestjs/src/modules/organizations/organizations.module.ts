import { Module } from '@nestjs/common';
import { PrismaModule } from '../../common/prisma/prisma.module';
import { OrganizationsController } from './organizations.controller';
import { OrganizationsService } from './organizations.service';
import { ApiKeyGuard } from '../../common/guards/api-key.guard';

@Module({
  imports: [PrismaModule],
  controllers: [OrganizationsController],
  providers: [OrganizationsService, ApiKeyGuard],
  exports: [OrganizationsService, ApiKeyGuard],
})
export class OrganizationsModule {}
