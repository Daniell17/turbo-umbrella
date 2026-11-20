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
  Query,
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
    summary: 'Compare 2–4 players for radar chart',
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

  @Get('open-shortlist')
  @ApiOperation({ summary: 'List the signed-in user StatsBomb open-data shortlist' })
  async listOpenShortlist(@Request() req) {
    return this.recruitmentService.listOpenShortlist(req.user.id);
  }

  @Put('open-shortlist')
  @ApiOperation({ summary: 'Replace the open-data shortlist' })
  async replaceOpenShortlist(@Request() req, @Body() body: { items?: unknown[] }) {
    return this.recruitmentService.replaceOpenShortlist(req.user.id, body?.items ?? []);
  }

  @Put('open-shortlist/item')
  @ApiOperation({ summary: 'Add or update one open-data shortlist player' })
  async upsertOpenShortlist(@Request() req, @Body() body: Record<string, unknown>) {
    return this.recruitmentService.upsertOpenShortlist(req.user.id, body);
  }

  @Delete('open-shortlist/:setKey/:playerId')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Remove one open-data shortlist player' })
  async removeOpenShortlist(
    @Request() req,
    @Param('setKey') setKey: string,
    @Param('playerId') playerId: string,
  ) {
    return this.recruitmentService.removeOpenShortlist(req.user.id, setKey, Number(playerId));
  }

  @Get('scouting-reports')
  @ApiOperation({ summary: 'List scouting reports for the signed-in user' })
  async listReports(
    @Request() req,
    @Query('player_id') playerId?: string,
    @Query('data_set') dataSet?: string,
  ) {
    const id = playerId ? Number(playerId) : undefined;
    return this.recruitmentService.listScoutingReports(
      req.user.id,
      id && Number.isFinite(id) ? id : undefined,
      dataSet,
    );
  }

  @Post('scouting-reports')
  @HttpCode(HttpStatus.CREATED)
  @ApiOperation({ summary: 'Create a scouting report' })
  async createReport(@Request() req, @Body() body: Record<string, unknown>) {
    return this.recruitmentService.createScoutingReport(req.user.id, body);
  }

  @Patch('scouting-reports/:id')
  @ApiOperation({ summary: 'Update a scouting report' })
  async updateReport(@Request() req, @Param('id') id: string, @Body() body: Record<string, unknown>) {
    return this.recruitmentService.updateScoutingReport(req.user.id, id, body);
  }

  @Delete('scouting-reports/:id')
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Delete a scouting report' })
  async deleteReport(@Request() req, @Param('id') id: string) {
    return this.recruitmentService.deleteScoutingReport(req.user.id, id);
  }

  @Get('notes')
  @ApiOperation({ summary: 'Read one scout note (report draft, match note, …)' })
  async getNote(@Request() req, @Query('scope') scope: string, @Query('ref') refKey: string) {
    return this.recruitmentService.getScoutNote(req.user.id, scope, refKey);
  }

  @Put('notes')
  @ApiOperation({ summary: 'Create or replace a scout note' })
  async putNote(@Request() req, @Body() body: Record<string, unknown>) {
    return this.recruitmentService.putScoutNote(req.user.id, body);
  }
}
