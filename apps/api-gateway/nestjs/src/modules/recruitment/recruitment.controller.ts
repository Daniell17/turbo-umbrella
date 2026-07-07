import {
  Body,
  Controller,
  Delete,
  Get,
  HttpCode,
  HttpStatus,
  Param,
  Patch,
  Post,
  Put,
  Request,
  UseGuards,
} from '@nestjs/common';
import { ApiBearerAuth, ApiOperation, ApiTags } from '@nestjs/swagger';
import { JwtAuthGuard } from '../auth/guards/auth.guards';
import { RecruitmentService } from './recruitment.service';
import { UpdateShortlistItemStatusDto } from './dto/recruitment.dto';

@ApiTags('Recruitment')
@Controller('recruitment')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class RecruitmentController {
  constructor(private readonly recruitmentService: RecruitmentService) {}

  @Post('similar')
  @ApiOperation({ summary: 'Find players statistically similar to reference' })
  async similar(
    @Body()
    body: {
      reference_player_name: string;
      position_filter?: string;
      league_filter?: string;
      limit?: number;
    },
  ) {
    return this.recruitmentService.findSimilar(body);
  }

  @Post('compare')
  @ApiOperation({
    summary: 'Compare 2–3 players for radar chart',
    description:
      'Accepts player_stats UUIDs and/or player names. Returns normalized 0–100 radar metrics from PlayerSeasonStats.',
  })
  async compare(
    @Body()
    body: {
      player_ids?: string[];
      player_names?: string[];
      season?: string;
      league_filter?: string;
    },
  ) {
    return this.recruitmentService.comparePlayers(body);
  }

  @Post('shortlists')
  @HttpCode(HttpStatus.CREATED)
  @ApiOperation({ summary: 'Create recruitment shortlist' })
  async createShortlist(@Request() req, @Body() body: { name: string }) {
    return this.recruitmentService.createShortlist(req.user.id, body.name);
  }

  @Get('shortlists')
  @ApiOperation({ summary: 'List recruitment shortlists' })
  async listShortlists(@Request() req) {
    const shortlists = await this.recruitmentService.listShortlists(req.user.id);
    return { shortlists };
  }

  @Get('shortlists/:id')
  @ApiOperation({ summary: 'Get recruitment shortlist by ID' })
  async getShortlist(@Param('id') id: string, @Request() req) {
    return this.recruitmentService.getShortlist(id, req.user.id);
  }

  @Put('shortlists/:id')
  @ApiOperation({ summary: 'Rename recruitment shortlist' })
  async updateShortlist(
    @Param('id') id: string,
    @Request() req,
    @Body() body: { name: string },
  ) {
    return this.recruitmentService.updateShortlist(id, req.user.id, body.name);
  }

  @Delete('shortlists/:id')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Delete recruitment shortlist' })
  async deleteShortlist(@Param('id') id: string, @Request() req) {
    return this.recruitmentService.deleteShortlist(id, req.user.id);
  }

  @Post('shortlists/:id/items')
  @HttpCode(HttpStatus.CREATED)
  @ApiOperation({ summary: 'Add player to shortlist' })
  async addItem(
    @Param('id') id: string,
    @Request() req,
    @Body() body: { player_stats_id: string; notes?: string },
  ) {
    return this.recruitmentService.addToShortlist(
      id,
      req.user.id,
      body.player_stats_id,
      body.notes,
    );
  }

  @Put('shortlists/:id/items/:itemId')
  @ApiOperation({ summary: 'Update shortlist item notes' })
  async updateItem(
    @Param('id') id: string,
    @Param('itemId') itemId: string,
    @Request() req,
    @Body() body: { notes?: string },
  ) {
    return this.recruitmentService.updateShortlistItem(id, itemId, req.user.id, body.notes);
  }

  @Patch('shortlists/:id/items/:itemId/status')
  @ApiOperation({ summary: 'Update shortlist item pipeline status' })
  async updateItemStatus(
    @Param('id') id: string,
    @Param('itemId') itemId: string,
    @Request() req,
    @Body() body: UpdateShortlistItemStatusDto,
  ) {
    return this.recruitmentService.updateShortlistItemStatus(
      id,
      itemId,
      req.user.id,
      body.status,
    );
  }

  @Delete('shortlists/:id/items/:itemId')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Remove player from shortlist' })
  async removeItem(
    @Param('id') id: string,
    @Param('itemId') itemId: string,
    @Request() req,
  ) {
    return this.recruitmentService.removeFromShortlist(id, itemId, req.user.id);
  }
}
