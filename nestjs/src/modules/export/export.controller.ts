import {
  Controller,
  Get,
  Post,
  Param,
  Query,
  Body,
  UseGuards,
  Request,
  Res,
  HttpCode,
  HttpStatus,
} from '@nestjs/common';
import { Response } from 'express';
import {
  ApiTags,
  ApiOperation,
  ApiResponse,
  ApiBearerAuth,
  ApiQuery,
} from '@nestjs/swagger';
import { ExportService } from './export.service';
import { JwtAuthGuard } from '../auth/guards/auth.guards';
import {
  CreateExportDto,
  ExportQueryDto,
  ExportResponseDto,
} from './dto/export.dto';

@ApiTags('Export')
@Controller('export')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class ExportController {
  constructor(private readonly exportService: ExportService) {}

  @Post('analysis')
  @HttpCode(HttpStatus.CREATED)
  @ApiOperation({ summary: 'Export analysis data' })
  @ApiResponse({ status: 201, description: 'Export created successfully' })
  async exportAnalysis(
    @Body() createExportDto: CreateExportDto,
    @Request() req,
  ) {
    return {
      message: 'Export created successfully',
      data: await this.exportService.create(createExportDto, req.user.id),
    };
  }

  @Post('team-data')
  @HttpCode(HttpStatus.CREATED)
  @ApiOperation({ summary: 'Export team data' })
  @ApiResponse({ status: 201, description: 'Export created successfully' })
  async exportTeamData(
    @Body() createExportDto: CreateExportDto,
    @Request() req,
  ) {
    return {
      message: 'Export created successfully',
      data: await this.exportService.create(createExportDto, req.user.id),
    };
  }

  @Get()
  @ApiOperation({ summary: 'Get all exports for the authenticated user' })
  @ApiQuery({ name: 'skip', required: false, type: Number })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  @ApiQuery({ name: 'status', required: false, enum: ['pending', 'processing', 'completed', 'failed'] })
  @ApiQuery({ name: 'exportType', required: false, enum: ['analysis', 'team_data', 'player_stats', 'multiple_analyses'] })
  @ApiResponse({ status: 200, description: 'Exports retrieved successfully' })
  async findAll(@Request() req, @Query() query: ExportQueryDto) {
    return await this.exportService.findAll(req.user.id, query);
  }

  @Get('formats')
  @ApiOperation({ summary: 'Get available export formats' })
  @ApiResponse({ status: 200, description: 'Formats retrieved successfully' })
  async getFormats() {
    return {
      formats: ['json', 'csv', 'pdf'],
      exportTypes: ['analysis', 'team_data', 'player_stats', 'multiple_analyses'],
    };
  }

  @Get('schedule')
  @ApiOperation({ summary: 'Get export schedule (future feature)' })
  @ApiResponse({ status: 200, description: 'Schedule retrieved successfully' })
  async getSchedule() {
    return {
      message: 'Scheduled exports feature coming soon',
      schedules: [],
    };
  }

  @Get(':id')
  @ApiOperation({ summary: 'Get export by ID' })
  @ApiResponse({ status: 200, description: 'Export retrieved successfully' })
  @ApiResponse({ status: 404, description: 'Export not found' })
  async findOne(@Param('id') id: string, @Request() req) {
    return {
      data: await this.exportService.findOne(id, req.user.id),
    };
  }

  @Get('download/:fileName')
  @ApiOperation({ summary: 'Download export file' })
  @ApiResponse({ status: 200, description: 'File downloaded successfully' })
  @ApiResponse({ status: 404, description: 'File not found' })
  async download(
    @Param('fileName') fileName: string,
    @Request() req,
    @Res() res: Response,
  ) {
    const filePath = await this.exportService.getDownloadPath(fileName, req.user.id);
    return res.download(filePath);
  }
}

