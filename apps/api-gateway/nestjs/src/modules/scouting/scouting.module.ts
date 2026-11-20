import { Module } from '@nestjs/common';
import { HttpModule } from '@nestjs/axios';
import { ScoutingController } from './scouting.controller';
import { ScoutingService } from './scouting.service';
import { PrismaModule } from '../../common/prisma/prisma.module';
import { FootballModule } from '../football/football.module';

@Module({
  imports: [HttpModule, PrismaModule, FootballModule],
  controllers: [ScoutingController],
  providers: [ScoutingService],
})
export class ScoutingModule {}
