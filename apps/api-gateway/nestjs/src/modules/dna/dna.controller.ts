import { Controller, Get, UseGuards } from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiBearerAuth } from '@nestjs/swagger';
import { DNAService } from './dna.service';
import { JwtAuthGuard } from '../auth/guards/auth.guards';

@ApiTags('DNA')
@Controller('dna')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class DNAController {
    constructor(private readonly dnaService: DNAService) { }

    @Get()
    @ApiOperation({ summary: 'Get tactical DNA analysis information' })
    @ApiResponse({ status: 200, description: 'DNA info retrieved successfully' })
    async getDNAInfo() {
        return this.dnaService.getDNAInfo();
    }
}
