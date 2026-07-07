import { Module } from '@nestjs/common';
import { ConfigModule } from '@nestjs/config';
import { UnderstatController } from './understat.controller';
import { UnderstatJobsController } from './understat-jobs.controller';
import { UnderstatService } from './understat.service';
import { UnderstatJobsService } from './understat-jobs.service';
import { UnderstatScraperService } from './understat-scraper.service';
import { StatsWarehouseModule } from '../../domains/stats-warehouse/stats-warehouse.module';

@Module({
  imports: [ConfigModule, StatsWarehouseModule],
  controllers: [UnderstatController, UnderstatJobsController],
  providers: [UnderstatScraperService, UnderstatService, UnderstatJobsService],
  exports: [UnderstatService, UnderstatScraperService, UnderstatJobsService],
})
export class UnderstatModule {}
