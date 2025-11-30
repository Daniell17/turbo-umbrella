import {
  Controller,
  Get,
  Post,
  Put,
  Delete,
  Param,
  Query,
  Body,
  UseGuards,
  Request,
  HttpCode,
  HttpStatus,
} from '@nestjs/common';
import {
  ApiTags,
  ApiOperation,
  ApiResponse,
  ApiBearerAuth,
  ApiQuery,
} from '@nestjs/swagger';
import { FiltersService } from './filters.service';
import { JwtAuthGuard } from '../auth/guards/auth.guards';
import {
  CreateFilterPresetDto,
  UpdateFilterPresetDto,
  FilterQueryDto,
  FilterPresetResponseDto,
  FilterType,
} from './dto/filter.dto';

@ApiTags('Filters')
@Controller('filters')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class FiltersController {
  constructor(private readonly filtersService: FiltersService) {}

  @Post('save')
  @HttpCode(HttpStatus.CREATED)
  @ApiOperation({ summary: 'Save a filter preset' })
  @ApiResponse({ status: 201, description: 'Filter preset saved successfully' })
  async save(@Body() createFilterPresetDto: CreateFilterPresetDto, @Request() req) {
    return {
      message: 'Filter preset saved successfully',
      data: await this.filtersService.create(createFilterPresetDto, req.user.id),
    };
  }

  @Get('presets')
  @ApiOperation({ summary: 'Get all filter presets' })
  @ApiQuery({ name: 'skip', required: false, type: Number })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  @ApiQuery({ name: 'filterType', required: false, enum: ['analysis', 'team', 'player'] })
  @ApiQuery({ name: 'publicOnly', required: false, type: Boolean })
  @ApiResponse({ status: 200, description: 'Filter presets retrieved successfully' })
  async getPresets(@Request() req, @Query() query: FilterQueryDto) {
    return await this.filtersService.findAll(req.user.id, query);
  }

  @Get('presets/:id')
  @ApiOperation({ summary: 'Get filter preset by ID' })
  @ApiResponse({ status: 200, description: 'Filter preset retrieved successfully' })
  @ApiResponse({ status: 404, description: 'Filter preset not found' })
  async getPreset(@Param('id') id: string, @Request() req) {
    return {
      data: await this.filtersService.findOne(id, req.user.id),
    };
  }

  @Put('presets/:id')
  @ApiOperation({ summary: 'Update filter preset' })
  @ApiResponse({ status: 200, description: 'Filter preset updated successfully' })
  @ApiResponse({ status: 404, description: 'Filter preset not found' })
  async updatePreset(
    @Param('id') id: string,
    @Body() updateFilterPresetDto: UpdateFilterPresetDto,
    @Request() req,
  ) {
    return {
      message: 'Filter preset updated successfully',
      data: await this.filtersService.update(id, updateFilterPresetDto, req.user.id),
    };
  }

  @Delete('presets/:id')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Delete filter preset' })
  @ApiResponse({ status: 200, description: 'Filter preset deleted successfully' })
  @ApiResponse({ status: 404, description: 'Filter preset not found' })
  async deletePreset(@Param('id') id: string, @Request() req) {
    return await this.filtersService.remove(id, req.user.id);
  }

  @Post('apply')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Apply a filter' })
  @ApiResponse({ status: 200, description: 'Filter applied successfully' })
  async applyFilter(
    @Body() body: { filterType: FilterType; filters: any },
    @Request() req,
  ) {
    return {
      data: await this.filtersService.applyFilter(
        body.filterType,
        body.filters,
        req.user.id,
      ),
    };
  }
}

