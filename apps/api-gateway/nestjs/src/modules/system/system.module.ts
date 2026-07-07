import { Module } from '@nestjs/common';
import { ConfigModule } from '@nestjs/config';
import { PrismaModule } from '../../common/prisma/prisma.module';
import { StatsWarehouseModule } from '../../domains/stats-warehouse/stats-warehouse.module';
import { ScraperRunService } from '../ingestion/scraper-run.service';
import { SystemController } from './system.controller';
import { SystemService } from './system.service';

@Module({
  imports: [ConfigModule, PrismaModule, StatsWarehouseModule],
  controllers: [SystemController],
  providers: [SystemService, ScraperRunService],
})
export class SystemModule {}
