import { Module } from '@nestjs/common';
import { ConfigModule, ConfigService } from '@nestjs/config';
import { TypeOrmModule } from '@nestjs/typeorm';
import { ThrottlerModule } from '@nestjs/throttler';
import { CacheModule } from '@nestjs/cache-manager';
import { redisStore } from 'cache-manager-redis-yet';
import { AppController } from './app.controller';
import { AppService } from './app.service';
import { AnalysisModule } from './modules/analysis/analysis.module';
import { DnaModule } from './modules/dna/dna.module';
import { SimulationModule } from './modules/simulation/simulation.module';
import { AuthModule } from './modules/auth/auth.module';
import { TeamsModule } from './modules/teams/teams.module';
import { WebsocketModule } from './modules/websocket/websocket.module';
import { UploadModule } from './modules/upload/upload.module';
import { PythonApiModule } from './common/python-api/python-api.module';
import { UtilitiesModule } from './common/utilities/utilities.module';
import { configuration } from './config/configuration';

import { 
  User, 
  UserPreferences, 
  UserSettings, 
  Team, 
  Player, 
  Analysis, 
  AnalysisCollaborator, 
  AnalysisComment, 
  Notification 
} from './common/entities';

@Module({
  imports: [
    // Configuration
    ConfigModule.forRoot({
      isGlobal: true,
      load: [configuration],
      envFilePath: ['.env.local', '.env'],
    }),

    // Database
    TypeOrmModule.forRootAsync({
      imports: [ConfigModule],
      useFactory: (configService: ConfigService) => ({
        type: 'postgres',
        host: configService.get('database.host', 'localhost'),
        port: configService.get('database.port', 5432),
        username: configService.get('database.username', 'postgres'),
        password: configService.get('database.password', 'password'),
        database: configService.get('database.name', 'football_analysis'),
        entities: [
          User,
          UserPreferences,
          UserSettings,
          Team,
          Player,
          Analysis,
          AnalysisCollaborator,
          AnalysisComment,
          Notification,
        ],
        synchronize: configService.get('database.synchronize', false),
        logging: configService.get('database.logging', false),
      }),
      inject: [ConfigService],
    }),

    // Rate limiting
    ThrottlerModule.forRoot([
      {
        ttl: 60000, // 1 minute
        limit: 100, // 100 requests per minute
      },
    ]),

    // Caching
    CacheModule.registerAsync({
      isGlobal: true,
      useFactory: async () => {
        const store = await redisStore({
          socket: {
            host: process.env.REDIS_HOST || 'localhost',
            port: parseInt(process.env.REDIS_PORT || '6379'),
          },
          password: process.env.REDIS_PASSWORD || undefined,
          database: parseInt(process.env.REDIS_DB || '0'),
        });

        return {
          store: store as any,
          ttl: 300,
        };
      },
    }),

    PythonApiModule,
    UtilitiesModule,

    AnalysisModule,
    DnaModule,
    SimulationModule,
    AuthModule,
    TeamsModule,
    WebsocketModule,
    UploadModule,
  ],
  controllers: [AppController],
  providers: [AppService],
})
export class AppModule {}
