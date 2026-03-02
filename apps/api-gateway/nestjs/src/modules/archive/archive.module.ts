import { Module } from '@nestjs/common';
import { HttpModule } from '@nestjs/axios';
import { ConfigModule } from '@nestjs/config';
import { ArchiveController } from './archive.controller';
import { ArchiveService } from './archive.service';

@Module({
    imports: [HttpModule, ConfigModule],
    controllers: [ArchiveController],
    providers: [ArchiveService],
})
export class ArchiveModule {}
