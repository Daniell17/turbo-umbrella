import { Module } from '@nestjs/common';
import { ExportController } from './export.controller';
import { ImportController } from './import.controller';
import { ExportService } from './export.service';
import { PrismaModule } from '../../common/prisma/prisma.module';
import { MlProxyModule } from '../ml-proxy/ml-proxy.module';

@Module({
  imports: [PrismaModule, MlProxyModule],
  controllers: [ExportController, ImportController],
  providers: [ExportService],
  exports: [ExportService],
})
export class ExportModule {}

