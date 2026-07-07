import { Module } from '@nestjs/common';
import { HttpModule } from '@nestjs/axios';
import { ScoutingController } from './scouting.controller';
import { ScoutingService } from './scouting.service';
import { PrismaModule } from '../../common/prisma/prisma.module';

@Module({
  imports: [HttpModule, PrismaModule],
  controllers: [ScoutingController],
  providers: [ScoutingService],
})
export class ScoutingModule {}
