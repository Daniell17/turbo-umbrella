import { Logger, Module } from '@nestjs/common';
import { ConfigModule, ConfigService } from '@nestjs/config';
import { ThrottlerModule } from '@nestjs/throttler';
import { CacheModule } from '@nestjs/cache-manager';
import { redisStore } from 'cache-manager-redis-yet';
import { AppController } from './app.controller';
import { AppService } from './app.service';
import { AuthModule } from './modules/auth/auth.module';
import { TeamsModule } from './modules/teams/teams.module';
import { FootballModule } from './modules/football/football.module';
import { UnderstatModule } from './modules/understat/understat.module';
import { QStashModule } from './modules/qstash/qstash.module';
import { SearchModule } from './modules/search/search.module';
import { PlayersModule } from './modules/players/players.module';
import { AnalysisModule } from './modules/analysis/analysis.module';
import { NotificationsModule } from './modules/notifications/notifications.module';
import { ExportModule } from './modules/export/export.module';
import { FiltersModule } from './modules/filters/filters.module';
import { CollaborationModule } from './modules/collaboration/collaboration.module';
import { AnalyticsModule } from './modules/analytics/analytics.module';
import { PredictionsModule } from './modules/predictions/predictions.module';
import { SimulatorModule } from './modules/simulator/simulator.module';
import { DNAModule } from './modules/dna/dna.module';
import { ArchiveModule } from './modules/archive/archive.module';
import { PrismaModule } from './common/prisma/prisma.module';
import { configuration } from './config/configuration';
import { resolve } from 'path';

@Module({
  imports: [
    // Configuration (load root .env when run from monorepo so FOOTBALL_DATA_API_KEY etc. are available)
    ConfigModule.forRoot({
      isGlobal: true,
      load: [configuration],
      envFilePath: [
        '.env.local',
        '.env',
        resolve(process.cwd(), '../../../.env'),
      ],
    }),

    PrismaModule,

    // Rate limiting
    ThrottlerModule.forRoot([
      {
        ttl: 60000, // 1 minute
        limit: 100, // 100 requests per minute
      },
    ]),

    // Caching (optional - falls back to in-memory if Redis unavailable)
    CacheModule.registerAsync({
      isGlobal: true,
      imports: [ConfigModule],
      inject: [ConfigService],
      useFactory: async (configService: ConfigService) => {
        const redisUrl =
          configService.get<string>('redis.url') || process.env.REDIS_URL;
        const redisHost =
          configService.get<string>('redis.host') ||
          process.env.REDIS_HOST ||
          'localhost';
        const redisPort =
          configService.get<number>('redis.port') ||
          parseInt(process.env.REDIS_PORT || '6379', 10);
        const redisPassword =
          configService.get<string>('redis.password') ||
          process.env.REDIS_PASSWORD;
        const redisDb =
          configService.get<number>('redis.db') ||
          parseInt(process.env.REDIS_DB || '0', 10);

        try {
          const store = await redisStore(
            redisUrl
              ? { url: redisUrl }
              : {
                  socket: {
                    host: redisHost,
                    port: redisPort,
                  },
                  password: redisPassword || undefined,
                  database: redisDb,
                },
          );

          return {
            store: store as any,
            ttl: 300000,
          };
        } catch (error) {
          const logger = new Logger('CacheModule');
          logger.warn(
            `Redis connection failed, using in-memory cache: ${error instanceof Error ? error.message : 'Unknown error'}`,
          );
          return {
            ttl: 300000,
          };
        }
      },
    }),

    AuthModule,
    TeamsModule,
    FootballModule,
    QStashModule,
    UnderstatModule,
    SearchModule,
    PlayersModule,
    AnalysisModule,
    NotificationsModule,
    ExportModule,
    FiltersModule,
    CollaborationModule,
    AnalyticsModule,
    PredictionsModule,
    SimulatorModule,
    DNAModule,
    ArchiveModule,
  ],
  controllers: [AppController],
  providers: [AppService],
})
export class AppModule { }
