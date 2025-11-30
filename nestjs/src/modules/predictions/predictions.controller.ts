import {
  Controller,
  Get,
  Post,
  Put,
  Param,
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
} from '@nestjs/swagger';
import { PredictionsService } from './predictions.service';
import { JwtAuthGuard } from '../auth/guards/auth.guards';

@ApiTags('Predictions')
@Controller('predictions')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class PredictionsController {
  constructor(private readonly predictionsService: PredictionsService) {}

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

