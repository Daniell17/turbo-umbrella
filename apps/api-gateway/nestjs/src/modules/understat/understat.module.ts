import { Module } from '@nestjs/common';
import { ConfigModule } from '@nestjs/config';
import { UnderstatController } from './understat.controller';
import { UnderstatJobsController } from './understat-jobs.controller';
import { UnderstatService } from './understat.service';
import { UnderstatJobsService } from './understat-jobs.service';
import { UnderstatScraperService } from './understat-scraper.service';

@Module({
  imports: [ConfigModule],
  controllers: [UnderstatController, UnderstatJobsController],
  providers: [UnderstatScraperService, UnderstatService, UnderstatJobsService],
  exports: [UnderstatService, UnderstatScraperService, UnderstatJobsService],
})
export class UnderstatModule {}
