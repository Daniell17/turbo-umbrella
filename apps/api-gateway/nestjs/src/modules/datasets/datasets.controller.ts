import { Body, Controller, Get, Param, ParseUUIDPipe, Post, Request, UseGuards } from '@nestjs/common';
import { ApiBearerAuth, ApiOperation, ApiTags } from '@nestjs/swagger';
import { JwtAuthGuard } from '../auth/guards/auth.guards';
import { DatasetsService } from './datasets.service';
import { UploadTagDatasetDto } from './dto/upload-dataset.dto';

@ApiTags('Datasets')
@Controller('datasets')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class DatasetsController {
  constructor(private readonly datasets: DatasetsService) {}

  @Post('tags')
  @ApiOperation({ summary: 'Store a Studio tag dataset (match meta + events) for the signed-in user or organization' })
  upload(@Request() req: { user: { id: string } }, @Body() dto: UploadTagDatasetDto) {
    return this.datasets.upload(req.user.id, dto);
  }

  @Get('tags')
  @ApiOperation({ summary: 'List tag datasets you own or that belong to your organizations' })
  list(@Request() req: { user: { id: string } }) {
    return this.datasets.list(req.user.id);
  }

  @Get('tags/:id')
  @ApiOperation({ summary: 'Read one tag dataset, including the stored JSON' })
  get(@Request() req: { user: { id: string } }, @Param('id', ParseUUIDPipe) id: string) {
    return this.datasets.get(req.user.id, id);
  }
}
