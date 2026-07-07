import { Module } from '@nestjs/common';
import { AnalysisGateway } from './analysis.gateway';

@Module({
  providers: [AnalysisGateway],
  exports: [AnalysisGateway],
})
export class WebSocketModule {}
