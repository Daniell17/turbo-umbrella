import { Module } from '@nestjs/common';
import { HttpModule } from '@nestjs/axios';
import { ConfigModule } from '@nestjs/config';
import { FootballController } from './football.controller';
import { FootballService } from './football.service';
import { FootballRateLimitInterceptor } from './football-rate-limit.interceptor';
import { StatsWarehouseModule } from '../../domains/stats-warehouse/stats-warehouse.module';

@Module({
  imports: [
    HttpModule.register({
      timeout: 10000,
      maxRedirects: 5,
    }),
    ConfigModule,
    StatsWarehouseModule,
  ],
  controllers: [FootballController],
  providers: [FootballService, FootballRateLimitInterceptor],
  exports: [FootballService],
})
export class FootballModule {}
