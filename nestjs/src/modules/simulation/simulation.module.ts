import { Module } from '@nestjs/common';
import { SimulationController } from './simulation.controller';
import { SimulationService } from './simulation.service';
import { PythonApiModule } from '../../common/python-api/python-api.module';
import { WebsocketModule } from '../websocket/websocket.module';

@Module({
  imports: [PythonApiModule, WebsocketModule],
  controllers: [SimulationController],
  providers: [SimulationService],
  exports: [SimulationService],
})
export class SimulationModule {}
