import { Injectable } from '@nestjs/common';
import { readScraperFileCache, writeScraperFileCache } from '../../common/scraper/scraper-file-cache';
import { CACHE_MANAGER } from '@nestjs/cache-manager';
import { Inject } from '@nestjs/common';
import { Cache } from 'cache-manager';
import { ConfigService } from '@nestjs/config';

@Injectable()
export class ScraperCacheService {
  constructor(
    @Inject(CACHE_MANAGER) private readonly cache: Cache,
    private readonly configService: ConfigService,
  ) {}

  private ttlMs(source: string): number {
    const key = source === 'fbref' ? 'fbref.cacheTtlSeconds' : 'understat.cacheTtlSeconds';
    const seconds = this.configService.get<number>(key) ?? 21600;
    return seconds * 1000;
  }

  async get<T>(source: string, key: string): Promise<T | null> {
    const redisKey = `scraper_${source}_${key}`;
    const fromRedis = await this.cache.get<T>(redisKey);
    if (fromRedis) return fromRedis;
    return readScraperFileCache<T>(source, key);
  }

  async set(source: string, key: string, payload: unknown): Promise<void> {
    const redisKey = `scraper_${source}_${key}`;
    await this.cache.set(redisKey, payload, this.ttlMs(source));
    writeScraperFileCache(source, key, payload);
  }
}
