import {
  Controller,
  Get,
  Post,
  Put,
  Delete,
  Body,
  Param,
  Query,
  UseGuards,
  Request,
  UseInterceptors,
  UploadedFile,
  HttpCode,
  HttpStatus,
} from '@nestjs/common';
import { FileInterceptor } from '@nestjs/platform-express';
import {
  ApiTags,
  ApiOperation,
  ApiResponse,
  ApiBearerAuth,
  ApiQuery,
  ApiConsumes,
  ApiBody,
} from '@nestjs/swagger';
import { AnalysisService } from './analysis.service';
import { JwtAuthGuard } from '../auth/guards/auth.guards';
import {
  CreateAnalysisDto,
  UpdateAnalysisDto,
  AnalysisQueryDto,
  AnalysisResponseDto,
} from './dto/analysis.dto';

@ApiTags('Analysis')
@Controller('analyses')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class AnalysisController {
  constructor(private readonly analysisService: AnalysisService) {}

  @Post()
  @HttpCode(HttpStatus.CREATED)
  @UseInterceptors(FileInterceptor('video'))
  @ApiConsumes('multipart/form-data')
  @ApiOperation({ summary: 'Create a new analysis' })
  @ApiBody({
    schema: {
      type: 'object',
      properties: {
        title: { type: 'string' },
        description: { type: 'string' },
        teamId: { type: 'string', format: 'uuid' },
        isPublic: { type: 'boolean' },
        video: {
          type: 'string',
          format: 'binary',
        },
      },
    },
  })
  @ApiResponse({ status: 201, description: 'Analysis created successfully' })
  @ApiResponse({ status: 400, description: 'Bad request' })
  async create(
    @Request() req,
    @Body() createAnalysisDto: CreateAnalysisDto,
    @UploadedFile() video?: Express.Multer.File,
  ) {
    return {
      message: 'Analysis created successfully',
      data: await this.analysisService.create(createAnalysisDto, req.user.id, video),
    };
  }

  @Get()
  @ApiOperation({ summary: 'Get all analyses for the authenticated user' })
  @ApiQuery({ name: 'skip', required: false, type: Number })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  @ApiQuery({ name: 'search', required: false, type: String })
  @ApiQuery({ name: 'status', required: false, enum: ['pending', 'processing', 'completed', 'failed'] })
  @ApiQuery({ name: 'teamId', required: false, type: String })
  @ApiResponse({ status: 200, description: 'Analyses retrieved successfully' })
  async findAll(@Request() req, @Query() query: AnalysisQueryDto) {
    return await this.analysisService.findAll(req.user.id, query);
  }

  @Get(':id')
  @ApiOperation({ summary: 'Get analysis by ID' })
  @ApiResponse({ status: 200, description: 'Analysis retrieved successfully' })
  @ApiResponse({ status: 404, description: 'Analysis not found' })
  async findOne(@Param('id') id: string, @Request() req) {
    return {
      data: await this.analysisService.findOne(id, req.user.id),
    };
  }

  @Get(':id/status')
  @ApiOperation({ summary: 'Get analysis status and progress' })
  @ApiResponse({ status: 200, description: 'Status retrieved successfully' })
  @ApiResponse({ status: 404, description: 'Analysis not found' })
  async getStatus(@Param('id') id: string, @Request() req) {
    return {
      data: await this.analysisService.getStatus(id, req.user.id),
    };
  }

  @Put(':id')
  @ApiOperation({ summary: 'Update analysis' })
  @ApiResponse({ status: 200, description: 'Analysis updated successfully' })
  @ApiResponse({ status: 404, description: 'Analysis not found' })
  async update(
    @Param('id') id: string,
    @Body() updateAnalysisDto: UpdateAnalysisDto,
    @Request() req,
  ) {
    return {
      message: 'Analysis updated successfully',
      data: await this.analysisService.update(id, updateAnalysisDto, req.user.id),
    };
  }

  @Delete(':id')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Delete analysis' })
  @ApiResponse({ status: 200, description: 'Analysis deleted successfully' })
  @ApiResponse({ status: 404, description: 'Analysis not found' })
  async remove(@Param('id') id: string, @Request() req) {
    return await this.analysisService.remove(id, req.user.id);
  }
}

