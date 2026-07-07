import { Module } from '@nestjs/common';
import { PrismaModule } from '../../common/prisma/prisma.module';
import {
  MatchSeasonStatsRepository,
  PlayerMarketValueRepository,
  PlayerStatsRepository,
  TeamSeasonStatsRepository,
} from './repositories/warehouse.repositories';
import { ScraperCacheService } from './scraper-cache.service';
import { ScraperRegistry } from './scraper.registry';
import { SofaScoreAdapter, TransfermarktAdapter } from './adapters/sofascore-transfermarkt.adapters';
import { StatsQueryService } from './stats-query.service';

@Module({
  imports: [PrismaModule],
  providers: [
    PlayerStatsRepository,
    TeamSeasonStatsRepository,
    MatchSeasonStatsRepository,
    PlayerMarketValueRepository,
    ScraperCacheService,
    ScraperRegistry,
    SofaScoreAdapter,
    TransfermarktAdapter,
    StatsQueryService,
  ],
  exports: [
    PlayerStatsRepository,
    TeamSeasonStatsRepository,
    MatchSeasonStatsRepository,
    PlayerMarketValueRepository,
    ScraperCacheService,
    ScraperRegistry,
    StatsQueryService,
  ],
})
export class StatsWarehouseModule {}
