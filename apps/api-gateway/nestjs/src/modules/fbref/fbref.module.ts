import { Module } from '@nestjs/common';
import { FbrefController } from './fbref.controller';
import { FbrefScraperService } from './fbref-scraper.service';
import { StatsWarehouseModule } from '../../domains/stats-warehouse/stats-warehouse.module';

@Module({
  imports: [StatsWarehouseModule],
  controllers: [FbrefController],
  providers: [FbrefScraperService],
  exports: [FbrefScraperService],
})
export class FbrefModule {}
