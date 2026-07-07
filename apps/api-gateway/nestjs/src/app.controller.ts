import { Controller, Get, HttpCode, HttpStatus, Options } from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse } from '@nestjs/swagger';
import { PrismaService } from './common/prisma/prisma.service';
import { PythonClientService } from './shared/integrations/python-client/python-client.service';

type MlHealth = {
  status?: string;
  degraded_mode?: boolean;
  modules_available?: Record<string, boolean>;
  analysis_modules_available?: boolean;
};

@ApiTags('Health')
@Controller()
export class AppController {
  constructor(
    private prisma: PrismaService,
    private readonly python: PythonClientService,
  ) {}

  @Get()
  @ApiOperation({ summary: 'API Information' })
  async getApiInfo() {
    return {
      name: 'Football Tactical Analysis Gateway',
      version: '1.0.0',
      description: 'API for football match analysis and simulation',
      documentation: '/api/docs',
    };
  }

  @Options(['', 'health'])
  @HttpCode(HttpStatus.NO_CONTENT)
  @ApiOperation({ summary: 'CORS preflight for public root and health routes' })
  preflight() {
    return;
  }

  @Get('health')
  @ApiOperation({ summary: 'Health check endpoint' })
  @ApiResponse({ status: 200, description: 'Service is healthy' })
  async healthCheck() {
    let database: 'connected' | 'disconnected' = 'disconnected';
    try {
      await this.prisma.$queryRaw`SELECT 1`;
      database = 'connected';
    } catch (error) {
      return {
        status: 'error',
        timestamp: new Date().toISOString(),
        database: 'disconnected',
        error: error.message,
        degraded_mode: true,
        modules_available: {},
      };
    }

    const ml = await this.python.getSafe<MlHealth>('/health', {
      status: 'unavailable',
      degraded_mode: true,
      modules_available: {},
    });

    const modulesAvailable = ml.modules_available ?? {
      analysis: ml.analysis_modules_available ?? false,
    };
    const degradedMode =
      ml.degraded_mode ?? !(ml.analysis_modules_available ?? false);

    return {
      status: database === 'connected' ? 'ok' : 'error',
      timestamp: new Date().toISOString(),
      database,
      ml_core: ml.status ?? 'unavailable',
      degraded_mode: degradedMode,
      modules_available: modulesAvailable,
    };
  }
}
