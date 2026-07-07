import { Module } from '@nestjs/common';
import { HttpModule } from '@nestjs/axios';
import { DNAController } from './dna.controller';
import { DNAService } from './dna.service';
import { PrismaModule } from '../../common/prisma/prisma.module';

@Module({
    imports: [HttpModule, PrismaModule],
    controllers: [DNAController],
    providers: [DNAService],
    exports: [DNAService],
})
export class DNAModule { }
