import { Injectable } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';

@Injectable()
export class AppService {
  constructor(
    private readonly configService: ConfigService,
  ) {}

  getHealth() {
    return {
      status: 'healthy',
      message: 'Football Tactical Analysis API is running',
      timestamp: new Date().toISOString(),
      version: '1.0.0',
    };
  }

  async getDetailedHealth() {
    return {
      status: 'healthy',
      message: 'Football Tactical Analysis API is running',
      timestamp: new Date().toISOString(),
      version: '1.0.0',
      services: {
        nestjs: {
          status: 'healthy',
          uptime: process.uptime(),
          memory: process.memoryUsage(),
        },
      },
      environment: this.configService.get('nodeEnv'),
    };
  }
}
