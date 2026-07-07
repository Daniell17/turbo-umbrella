import { Module } from '@nestjs/common';
import { AnalysisController } from './analysis.controller';
import { AnalysisSharedController } from './analysis-shared.controller';
import { AnalysisResultsController } from './analysis-results.controller';
import { AnalysisService } from './analysis.service';
import { AnalysisMarkersService } from './analysis-markers.service';
import { AnalysisUploadInterceptor } from './analysis-upload.interceptor';
import { PrismaModule } from '../../common/prisma/prisma.module';
import { MlProxyModule } from '../ml-proxy/ml-proxy.module';
import { CollaborationModule } from '../collaboration/collaboration.module';
import { WebSocketModule } from '../websocket/websocket.module';

@Module({
  imports: [PrismaModule, MlProxyModule, CollaborationModule, WebSocketModule],
  controllers: [AnalysisController, AnalysisSharedController, AnalysisResultsController],
  providers: [AnalysisService, AnalysisMarkersService, AnalysisUploadInterceptor],
  exports: [AnalysisService, AnalysisMarkersService],
})
export class AnalysisModule {}

