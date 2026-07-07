import { Module } from '@nestjs/common';
import { HttpModule } from '@nestjs/axios';
import { ConfigModule } from '@nestjs/config';
import { ArchiveController } from './archive.controller';
import { ArchiveService } from './archive.service';
import { PrismaModule } from '../../common/prisma/prisma.module';

@Module({
    imports: [HttpModule, ConfigModule, PrismaModule],
    controllers: [ArchiveController],
    providers: [ArchiveService],
})
export class ArchiveModule {}
