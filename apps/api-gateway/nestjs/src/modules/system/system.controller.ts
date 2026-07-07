import { Controller, Get, HttpCode, HttpStatus, Options } from '@nestjs/common';
import { ApiOperation, ApiResponse, ApiTags } from '@nestjs/swagger';
import { SystemService } from './system.service';

@ApiTags('System')
@Controller('system')
export class SystemController {
  constructor(private readonly systemService: SystemService) {}

  @Options(['status', 'status/deep'])
  @HttpCode(HttpStatus.NO_CONTENT)
  @ApiOperation({ summary: 'CORS preflight for public system status routes' })
  preflight() {
    return;
  }

  @Get('status')
  @ApiOperation({
    summary: 'System status including ML degraded mode',
    description:
      'Aggregates database connectivity, ML core health, warehouse counts, scraper runs, and version info.',
  })
  @ApiResponse({ status: 200, description: 'System status retrieved' })
  async getStatus() {
    return this.systemService.getStatus();
  }

  @Get('status/deep')
  @ApiOperation({
    summary: 'Deep health check',
    description:
      'Runs database ping, ML core health, and a warehouse row count in parallel.',
  })
  @ApiResponse({ status: 200, description: 'Deep health status retrieved' })
  async getDeepStatus() {
    return this.systemService.getDeepStatus();
  }
}
