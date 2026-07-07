import { Module } from '@nestjs/common';
import { IngestionOrchestratorService } from './ingestion-orchestrator.service';
import { IngestionJobsService } from './ingestion-jobs.service';
import { FootballDataIngestionService } from './football-data-ingestion.service';
import { ScraperRunService } from './scraper-run.service';
import { UnderstatModule } from '../understat/understat.module';
import { FbrefModule } from '../fbref/fbref.module';
import { FootballModule } from '../football/football.module';
import { StatsWarehouseModule } from '../../domains/stats-warehouse/stats-warehouse.module';
import { StatsController } from '../../domains/stats-warehouse/stats.controller';
import { QStashModule } from '../qstash/qstash.module';

@Module({
  imports: [UnderstatModule, FbrefModule, FootballModule, StatsWarehouseModule, QStashModule],
  controllers: [StatsController],
  providers: [
    IngestionOrchestratorService,
    IngestionJobsService,
    FootballDataIngestionService,
    ScraperRunService,
  ],
  exports: [IngestionOrchestratorService, IngestionJobsService, ScraperRunService],
})
export class IngestionModule {}
