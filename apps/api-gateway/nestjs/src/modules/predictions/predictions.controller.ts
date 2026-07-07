import {
  Controller,
  Get,
  Post,
  Put,
  Param,
  Body,
  Query,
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
import { PredictionsService } from './predictions.service';
import { JwtAuthGuard } from '../auth/guards/auth.guards';

@ApiTags('Predictions')
@Controller('predictions')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class PredictionsController {
  constructor(private readonly predictionsService: PredictionsService) {}

  @Get('matches/predict')
  @ApiOperation({ summary: 'Get xG-based match outcome prediction from warehouse data' })
  @ApiQuery({ name: 'home_team', required: true, example: 'Arsenal' })
  @ApiQuery({ name: 'away_team', required: true, example: 'Chelsea' })
  @ApiQuery({ name: 'league', required: false, description: 'Legacy league ID', example: 39 })
  @ApiQuery({ name: 'season', required: false, example: '2025' })
  @ApiResponse({ status: 200, description: 'Match prediction retrieved' })
  async getMatchPrediction(
    @Query('home_team') homeTeam: string,
    @Query('away_team') awayTeam: string,
    @Query('league') leagueId?: string,
    @Query('season') season?: string,
  ) {
    return {
      data: await this.predictionsService.getMatchPrediction(
        homeTeam,
        awayTeam,
        leagueId ? parseInt(leagueId, 10) : undefined,
        season,
      ),
    };
  }

  @Get('teams/:teamKey/predict')
  @ApiOperation({ summary: 'Get team scoring/xG prediction from warehouse data' })
  @ApiQuery({ name: 'league', required: false, description: 'Legacy league ID', example: 39 })
  @ApiQuery({ name: 'season', required: false, example: '2025' })
  @ApiResponse({ status: 200, description: 'Team prediction retrieved' })
  async getTeamPrediction(
    @Param('teamKey') teamKey: string,
    @Query('league') leagueId?: string,
    @Query('season') season?: string,
  ) {
    return {
      data: await this.predictionsService.getTeamPrediction(
        decodeURIComponent(teamKey),
        leagueId ? parseInt(leagueId, 10) : undefined,
        season,
      ),
    };
  }

  @Get('analyses/:analysisId')
  @ApiOperation({ summary: 'List predictions generated for an analysis' })
  @ApiResponse({ status: 200, description: 'Predictions list retrieved' })
  async listAnalysisPredictions(
    @Param('analysisId') analysisId: string,
    @Request() req,
  ) {
    return {
      data: await this.predictionsService.listAnalysisPredictions(
        analysisId,
        req.user.id,
      ),
    };
  }

  @Post('analyses/:analysisId/generate')
  @HttpCode(HttpStatus.CREATED)
  @ApiOperation({ summary: 'Generate prediction for analysis' })
  @ApiResponse({ status: 201, description: 'Prediction generated successfully' })
  async generatePrediction(
    @Param('analysisId') analysisId: string,
    @Body() body: { predictionType: string },
    @Request() req,
  ) {
    return {
      message: 'Prediction generated successfully',
      data: await this.predictionsService.generatePrediction(
        analysisId,
        body.predictionType,
        req.user.id,
      ),
    };
  }

  @Get(':id/accuracy')
  @ApiOperation({ summary: 'Get prediction accuracy' })
  @ApiResponse({ status: 200, description: 'Accuracy retrieved successfully' })
  async getPredictionAccuracy(@Param('id') id: string) {
    return {
      data: await this.predictionsService.getPredictionAccuracy(id),
    };
  }

  @Put(':id/verify')
  @ApiOperation({ summary: 'Update prediction with actual value' })
  @ApiResponse({ status: 200, description: 'Prediction updated successfully' })
  async updatePredictionWithActual(
    @Param('id') id: string,
    @Body() body: { actualValue: any },
    @Request() req,
  ) {
    return {
      message: 'Prediction updated successfully',
      data: await this.predictionsService.updatePredictionWithActual(
        id,
        body.actualValue,
        req.user.id,
      ),
    };
  }
}
