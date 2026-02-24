import { Module } from '@nestjs/common';
import { HttpModule } from '@nestjs/axios';
import { DNAController } from './dna.controller';
import { DNAService } from './dna.service';

@Module({
    imports: [HttpModule],
    controllers: [DNAController],
    providers: [DNAService],
    exports: [DNAService],
})
export class DNAModule { }
