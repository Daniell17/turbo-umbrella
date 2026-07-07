import { Controller, Get, HttpCode, HttpStatus, Options, Param } from '@nestjs/common';
import { ApiOperation, ApiResponse, ApiTags } from '@nestjs/swagger';
import { AnalysisService } from './analysis.service';

@ApiTags('Analysis')
@Controller('analyses/shared')
export class AnalysisSharedController {
  constructor(private readonly analysisService: AnalysisService) {}

  @Options(':token')
  @HttpCode(HttpStatus.NO_CONTENT)
  @ApiOperation({ summary: 'CORS preflight for public shared analysis route' })
  preflight() {
    return;
  }

  @Get(':token')
  @ApiOperation({ summary: 'Public read-only view of a shared analysis' })
  @ApiResponse({ status: 200, description: 'Shared analysis retrieved' })
  @ApiResponse({ status: 404, description: 'Share link not found or revoked' })
  async getShared(@Param('token') token: string) {
    return {
      data: await this.analysisService.getSharedByToken(token),
    };
  }
}
