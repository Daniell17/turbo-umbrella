import { Module } from '@nestjs/common';
import { PlayersController } from './players.controller';
import { PlayersService } from './players.service';
import { PrismaModule } from '../../common/prisma/prisma.module';
import { FootballModule } from '../football/football.module';

@Module({
  imports: [PrismaModule, FootballModule],
  controllers: [PlayersController],
  providers: [PlayersService],
  exports: [PlayersService],
})
export class PlayersModule {}

