import { Injectable, Logger, NotFoundException } from '@nestjs/common';
import { PythonApiService } from '../../common/python-api/python-api.service';
import { WebsocketGateway } from '../websocket/websocket.gateway';
import {
  VideoUploadResponse,
  AnalysisStatus,
  AnalysisResult,
  MatchSummary,
  RichAnalysisData,
} from '../../common/python-api/python-api.service';

@Injectable()
export class AnalysisService {
  private readonly logger = new Logger(AnalysisService.name);

  constructor(
    private readonly pythonApiService: PythonApiService,
    private readonly websocketGateway: WebsocketGateway,
  ) {}

  async uploadAndAnalyzeVideo(file: Express.Multer.File): Promise<VideoUploadResponse> {
    try {
      this.logger.log(`Starting video analysis for file: ${file.originalname}`);
      
      const result = await this.pythonApiService.uploadAndAnalyzeVideo(file);
      
      // Notify WebSocket clients about the new analysis
      this.websocketGateway.notifyAnalysisStarted(result.analysis_id, file.originalname);
      
      // Start monitoring the analysis progress
      this.monitorAnalysisProgress(result.analysis_id);
      
      return result;
    } catch (error) {
      this.logger.error(`Failed to upload and analyze video: ${error.message}`);
      throw error;
    }
  }

  async getAnalysisStatus(analysisId: string): Promise<AnalysisStatus> {
    try {
      const status = await this.pythonApiService.getAnalysisStatus(analysisId);
      
      // Notify WebSocket clients about status updates
      this.websocketGateway.notifyAnalysisStatusUpdate(analysisId, status);
      
      return status;
    } catch (error) {
      this.logger.error(`Failed to get analysis status: ${error.message}`);
      throw error;
    }
  }

  async getAnalysisResults(analysisId: string): Promise<AnalysisResult[]> {
    try {
      const results = await this.pythonApiService.getAnalysisResults(analysisId);
      
      if (!results || results.length === 0) {
        throw new NotFoundException(`No analysis results found for ID: ${analysisId}`);
      }
      
      return results;
    } catch (error) {
      this.logger.error(`Failed to get analysis results: ${error.message}`);
      throw error;
    }
  }

  async getMatchSummary(analysisId: string): Promise<MatchSummary> {
    try {
      const summary = await this.pythonApiService.getMatchSummary(analysisId);
      return summary;
    } catch (error) {
      this.logger.error(`Failed to get match summary: ${error.message}`);
      throw error;
    }
  }

  async getTacticalInsights(analysisId: string): Promise<{
    insights: string[];
    summary: string;
    total_insights: number;
    analysis_points: number;
  }> {
    try {
      const insights = await this.pythonApiService.getTacticalInsights(analysisId);
      return insights;
    } catch (error) {
      this.logger.error(`Failed to get tactical insights: ${error.message}`);
      throw error;
    }
  }

  async getPerformanceMetrics(analysisId: string): Promise<{
    total_frames: number;
    player_detection_rate: number;
    formation_confidence: number;
    analysis_quality: string;
    last_analysis_timestamp: number;
  }> {
    try {
      const metrics = await this.pythonApiService.getPerformanceMetrics(analysisId);
      return metrics;
    } catch (error) {
      this.logger.error(`Failed to get performance metrics: ${error.message}`);
      throw error;
    }
  }

  async getRichAnalysisData(analysisId: string): Promise<RichAnalysisData> {
    try {
      const data = await this.pythonApiService.getRichAnalysisData(analysisId);
      return data;
    } catch (error) {
      this.logger.error(`Failed to get rich analysis data: ${error.message}`);
      throw error;
    }
  }

  async listAnalyses(): Promise<{
    analyses: Array<{
      analysis_id: string;
      status: string;
      filename: string;
      progress: number;
      in_memory: boolean;
    }>;
    total_count: number;
  }> {
    try {
      const analyses = await this.pythonApiService.listAnalyses();
      return analyses;
    } catch (error) {
      this.logger.error(`Failed to list analyses: ${error.message}`);
      throw error;
    }
  }

  private async monitorAnalysisProgress(analysisId: string): Promise<void> {
    const checkProgress = async () => {
      try {
        const status = await this.pythonApiService.getAnalysisStatus(analysisId);
        
        // Notify WebSocket clients about progress updates
        this.websocketGateway.notifyAnalysisProgress(analysisId, status);
        
        if (status.status === 'completed' || status.status === 'failed') {
          this.logger.log(`Analysis ${analysisId} completed with status: ${status.status}`);
          
          // Notify WebSocket clients about completion
          this.websocketGateway.notifyAnalysisCompleted(analysisId, status);
          return;
        }
        
        // Continue monitoring if still in progress
        if (status.status === 'processing' || status.status === 'queued') {
          setTimeout(checkProgress, 2000); // Check every 2 seconds
        }
      } catch (error) {
        this.logger.error(`Error monitoring analysis progress: ${error.message}`);
        this.websocketGateway.notifyAnalysisError(analysisId, error.message);
      }
    };
    
    // Start monitoring after a short delay
    setTimeout(checkProgress, 1000);
  }
}
