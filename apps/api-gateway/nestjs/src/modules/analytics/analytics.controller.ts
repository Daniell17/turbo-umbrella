import { Controller, Get, Query, UseGuards, Request } from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiBearerAuth } from '@nestjs/swagger';
import { AnalyticsService } from './analytics.service';
import { JwtAuthGuard } from '../auth/guards/auth.guards';

@ApiTags('Analytics')
@Controller('analytics')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class AnalyticsController {
  constructor(private readonly analyticsService: AnalyticsService) {}

  @Get('activity')
  @ApiOperation({ summary: 'Get user activity statistics' })
  @ApiResponse({ status: 200, description: 'Activity statistics retrieved successfully' })
  async getUserActivity(
    @Request() req,
    @Query('days') days?: number,
  ) {
    return {
      data: await this.analyticsService.getUserActivity(req.user.id, days || 30),
    };
  }

  @Get('usage')
  @ApiOperation({ summary: 'Get API usage statistics' })
  @ApiResponse({ status: 200, description: 'Usage statistics retrieved successfully' })
  async getApiUsageStatistics(@Request() req) {
    return {
      data: await this.analyticsService.getApiUsageStatistics(req.user.id),
    };
  }

  @Get('dashboard')
  @ApiOperation({ summary: 'Get dashboard data' })
  @ApiResponse({ status: 200, description: 'Dashboard data retrieved successfully' })
  async getDashboardData(@Request() req) {
    return {
      data: await this.analyticsService.getDashboardData(req.user.id),
    };
  }
}

