import { Logger, Module } from '@nestjs/common';
import { ConfigModule, ConfigService } from '@nestjs/config';
import { ThrottlerModule } from '@nestjs/throttler';
import { CacheModule } from '@nestjs/cache-manager';
import { redisStore } from 'cache-manager-redis-yet';
import { AppController } from './app.controller';
import { AppService } from './app.service';
import { PrismaModule } from './common/prisma/prisma.module';
import { PythonClientModule } from './shared/integrations/python-client/python-client.module';
import { DomainsModule } from './domains/domains.module';
import { configuration } from './config/configuration';
import { resolve } from 'path';
import { StorageModule } from './common/storage/storage.module';
import { EmailModule } from './common/email/email.module';

@Module({
  imports: [
    ConfigModule.forRoot({
      isGlobal: true,
      load: [configuration],
      envFilePath: ['.env.local', '.env', resolve(process.cwd(), '../../../.env')],
    }),
    PrismaModule,
    PythonClientModule,
    StorageModule,
    EmailModule,
    ThrottlerModule.forRootAsync({
      imports: [ConfigModule],
      inject: [ConfigService],
      useFactory: (configService: ConfigService) => [
        {
          ttl: configService.get<number>('rateLimit.ttlMs') ?? 60000,
          limit: configService.get<number>('rateLimit.max') ?? 100,
        },
      ],
    }),
    CacheModule.registerAsync({
      isGlobal: true,
      imports: [ConfigModule],
      inject: [ConfigService],
      useFactory: async (configService: ConfigService) => {
        const redisUrl = configService.get<string>('redis.url') || process.env.REDIS_URL;
        const redisHostSet = Boolean(process.env.REDIS_HOST);
        if (!redisUrl && !redisHostSet && process.env.NODE_ENV === 'production') {
          // No Redis configured (e.g. serverless deploy): use in-memory cache
          // instead of hanging on a localhost connection attempt.
          return { ttl: 300000 };
        }
        try {
          const store = await redisStore(
            redisUrl
              ? { url: redisUrl }
              : {
                  socket: {
                    host: configService.get<string>('redis.host') || 'localhost',
                    port: configService.get<number>('redis.port') || 6379,
                  },
                  password: configService.get<string>('redis.password') || undefined,
                  database: configService.get<number>('redis.db') || 0,
                },
          );
          return { store: store as any, ttl: 300000 };
        } catch (error) {
          const logger = new Logger('CacheModule');
          logger.warn(`Redis unavailable, using in-memory cache`);
          return { ttl: 300000 };
        }
      },
    }),
    DomainsModule,
  ],
  controllers: [AppController],
  providers: [AppService],
})
export class AppModule {}
