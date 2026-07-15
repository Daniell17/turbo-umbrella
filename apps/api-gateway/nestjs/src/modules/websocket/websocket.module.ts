import { Module } from '@nestjs/common';
import { JwtModule } from '@nestjs/jwt';
import { ConfigModule, ConfigService } from '@nestjs/config';
import { AnalysisGateway } from './analysis.gateway';
import { CollaborationGateway } from './collaboration.gateway';
import { PrismaModule } from '../../common/prisma/prisma.module';

@Module({
  imports: [
    PrismaModule,
    JwtModule.registerAsync({
      imports: [ConfigModule],
      useFactory: async (configService: ConfigService) => ({
        secret: configService.get('jwt.secret') || 'your-secret-key',
        signOptions: {
          expiresIn: configService.get('jwt.expiresIn') || '30m',
        },
      }),
      inject: [ConfigService],
    }),
  ],
  providers: [AnalysisGateway, CollaborationGateway],
  exports: [AnalysisGateway, CollaborationGateway],
})
export class WebSocketModule {}
