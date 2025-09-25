import { Module } from '@nestjs/common';
import { AnalysisController } from './analysis.controller';
import { AnalysisService } from './analysis.service';
import { PythonApiModule } from '../../common/python-api/python-api.module';
import { WebsocketModule } from '../websocket/websocket.module';

@Module({
  imports: [PythonApiModule, WebsocketModule],
  controllers: [AnalysisController],
  providers: [AnalysisService],
  exports: [AnalysisService],
})
export class AnalysisModule {}
