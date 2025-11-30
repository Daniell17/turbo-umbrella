import { Injectable, NotFoundException, Logger } from '@nestjs/common';
import { PrismaService } from '../../common/prisma/prisma.service';
import { HttpService } from '@nestjs/axios';
import { ConfigService } from '@nestjs/config';
import { firstValueFrom } from 'rxjs';

@Injectable()
export class PredictionsService {
  private readonly logger = new Logger(PredictionsService.name);
  private readonly pythonApiUrl: string;

  constructor(
    private prisma: PrismaService,
    private httpService: HttpService,
    private configService: ConfigService,
  ) {
    this.pythonApiUrl = this.configService.get<string>('pythonApi.url');
  }

  async generatePrediction(analysisId: string, predictionType: string, userId: string) {
    const analysis = await this.prisma.analysis.findFirst({
      where: {
        id: analysisId,
        OR: [
          { userId },
          {
            collaborators: {
              some: {
                userId,
                status: 'accepted',
              },
            },
          },
        ],
      },
    });

    if (!analysis) {
      throw new NotFoundException('Analysis not found');
    }

    if (analysis.status !== 'completed') {
      throw new NotFoundException('Analysis must be completed to generate predictions');
    }

    try {
      const response = await firstValueFrom(
        this.httpService.post(`${this.pythonApiUrl}/predict`, {
          analysis_id: analysisId,
          prediction_type: predictionType,
        }),
      );

      const prediction = await this.prisma.prediction.create({
        data: {
          analysisId,
          predictionType,
          predictedValue: response.data.predicted_value,
          confidenceScore: response.data.confidence_score,
        },
      });

      return prediction;
    } catch (error) {
      this.logger.error(`Prediction generation failed: ${error.message}`);
      throw error;
    }
  }

  async getPredictionAccuracy(predictionId: string) {
    const prediction = await this.prisma.prediction.findUnique({
      where: { id: predictionId },
    });

    if (!prediction) {
      throw new NotFoundException('Prediction not found');
    }

    return {
      predictionId,
      accuracyScore: prediction.accuracyScore,
      confidenceScore: prediction.confidenceScore,
      verified: !!prediction.verifiedAt,
    };
  }

  async updatePredictionWithActual(
    predictionId: string,
    actualValue: any,
    userId: string,
  ) {
    const prediction = await this.prisma.prediction.findUnique({
      where: { id: predictionId },
      include: {
        analysis: true,
      },
    });

    if (!prediction) {
      throw new NotFoundException('Prediction not found');
    }

    if (prediction.analysis.userId !== userId) {
      throw new NotFoundException('Not authorized');
    }

    const accuracy = this.calculateAccuracy(
      prediction.predictedValue,
      actualValue,
    );

    return await this.prisma.prediction.update({
      where: { id: predictionId },
      data: {
        actualValue,
        accuracyScore: accuracy,
        verifiedAt: new Date(),
      },
    });
  }

  private calculateAccuracy(predicted: any, actual: any): number {
    if (typeof predicted === 'number' && typeof actual === 'number') {
      const diff = Math.abs(predicted - actual);
      const max = Math.max(predicted, actual, 1);
      return Math.max(0, 1 - diff / max);
    }
    return predicted === actual ? 1 : 0;
  }
}

