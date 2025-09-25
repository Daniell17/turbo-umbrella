import { Injectable } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { PythonApiService } from './common/python-api/python-api.service';

@Injectable()
export class AppService {
  constructor(
    private readonly configService: ConfigService,
    private readonly pythonApiService: PythonApiService,
  ) {}

  getHealth() {
    return {
      status: 'healthy',
      message: 'Football Tactical Analysis Gateway is running',
      timestamp: new Date().toISOString(),
      version: '1.0.0',
    };
  }

  async getDetailedHealth() {
    const pythonApiHealth = await this.pythonApiService.checkHealth();
    
    return {
      status: 'healthy',
      message: 'Football Tactical Analysis Gateway is running',
      timestamp: new Date().toISOString(),
      version: '1.0.0',
      services: {
        nestjs: {
          status: 'healthy',
          uptime: process.uptime(),
          memory: process.memoryUsage(),
        },
        pythonApi: pythonApiHealth,
      },
      environment: this.configService.get('nodeEnv'),
      pythonApiUrl: this.configService.get('pythonApi.url'),
    };
  }
}
