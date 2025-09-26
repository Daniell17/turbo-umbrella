import { Module } from '@nestjs/common';
import { DnaController } from './dna.controller';
import { DnaService } from './dna.service';
import { PythonApiModule } from '../../common/python-api/python-api.module';
import { WebsocketModule } from '../websocket/websocket.module';

@Module({
  imports: [PythonApiModule, WebsocketModule],
  controllers: [DnaController],
  providers: [DnaService],
  exports: [DnaService],
})
export class DnaModule {}
