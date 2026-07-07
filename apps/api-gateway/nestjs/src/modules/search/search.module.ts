import { Module } from '@nestjs/common';
import { SearchController } from './search.controller';
import { SearchService } from './search.service';
import { PrismaModule } from '../../common/prisma/prisma.module';
import { StatsWarehouseModule } from '../../domains/stats-warehouse/stats-warehouse.module';

@Module({
  imports: [PrismaModule, StatsWarehouseModule],
  controllers: [SearchController],
  providers: [SearchService],
  exports: [SearchService],
})
export class SearchModule {}
