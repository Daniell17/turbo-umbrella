import { Module } from '@nestjs/common';
import { LoggerService } from './logger.service';
import { RedisService } from './redis.service';

// Utilities module for common services

@Module({
  providers: [LoggerService, RedisService],
  exports: [LoggerService, RedisService],
})
export class UtilitiesModule {}
