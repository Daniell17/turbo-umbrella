import { Injectable, Logger, HttpException, HttpStatus } from '@nestjs/common';
import { HttpService } from '@nestjs/axios';
import { ConfigService } from '@nestjs/config';
import { firstValueFrom } from 'rxjs';
import { timeout, catchError } from 'rxjs/operators';
import { AxiosError } from 'axios';

export interface VideoUploadResponse {
  analysis_id: string;
  message: string;
}

export interface AnalysisStatus {
  analysis_id: string;
  status: string;
  progress: number;
  current_frame?: number;
  total_frames?: number;
}

export interface AnalysisResult {
  timestamp: number;
  formations?: {
    team1: string;
    team2: string;
  };
  events: Array<{
    type: string;
    timestamp: number;
    position?: { x: number; y: number };
    team?: string;
    intensity?: number;
    phase?: string;
    movement?: string;
  }>;
  positioning?: {
    compactness: number;
    width: number;
    depth: number;
    ball_attraction: number;
  };
  tactical_insights: string[];
}

export interface MatchSummary {
  total_frames_analyzed: number;
  events_detected: Record<string, any>;
  average_positioning: Record<string, any>;
  formation_frequency: Record<string, any>;
  tactical_phases: Record<string, any>;
}

export interface RichAnalysisData {
  success: boolean;
  data: {
    id: string;
    status: string;
    totalFrames: number;
    playerDetectionRate: number;
    formationConfidence: number;
    analysisQuality: string;
    performanceMetrics: Record<string, any>;
    tacticalInsights: string[];
    formations: Record<string, any>;
    positioning: Record<string, any>;
    heatmaps: Record<string, any>;
    attackAnalysis: Record<string, any>;
    defenseAnalysis: Record<string, any>;
    events: Array<any>;
    passNetworks: Record<string, any>;
    matchSummary: Record<string, any>;
  };
}

@Injectable()
export class PythonApiService {
  private readonly logger = new Logger(PythonApiService.name);
  private readonly baseUrl: string;
  private readonly timeout: number;

  constructor(
    private readonly httpService: HttpService,
    private readonly configService: ConfigService,
  ) {
    this.baseUrl = this.configService.get('pythonApi.url');
    this.timeout = this.configService.get('pythonApi.timeout');
  }

  async checkHealth(): Promise<{ status: string; message?: string }> {
    try {
      const response = await firstValueFrom(
        this.httpService.get(`${this.baseUrl}/health`).pipe(
          timeout(this.timeout),
          catchError((error: AxiosError) => {
            this.logger.error(`Python API health check failed: ${error.message}`);
            throw new HttpException(
              'Python API is not available',
              HttpStatus.SERVICE_UNAVAILABLE,
            );
          }),
        ),
      );

      return {
        status: 'healthy',
        message: response.data.message || 'Python API is running',
      };
    } catch (error) {
      this.logger.error(`Python API health check failed: ${error.message}`);
      return {
        status: 'unhealthy',
        message: 'Python API is not available',
      };
    }
  }

  async uploadAndAnalyzeVideo(file: any): Promise<VideoUploadResponse> {
    try {
      const formData = new FormData();
      formData.append('video', new Blob([file.buffer as unknown as ArrayBuffer]), file.originalname);

      const response = await firstValueFrom(
        this.httpService.post(`${this.baseUrl}/analyze-video`, formData, {
          headers: {
            'Content-Type': 'multipart/form-data',
          },
        }).pipe(
          timeout(this.timeout),
          catchError(this.handleError),
        ),
      );

      this.logger.log(`Video uploaded successfully: ${response.data.analysis_id}`);
      return response.data;
    } catch (error) {
      this.logger.error(`Failed to upload video: ${error.message}`);
      throw error;
    }
  }

  async getAnalysisStatus(analysisId: string): Promise<AnalysisStatus> {
    try {
      const response = await firstValueFrom(
        this.httpService.get(`${this.baseUrl}/analysis/${analysisId}/status`).pipe(
          timeout(this.timeout),
          catchError(this.handleError),
        ),
      );

      return response.data;
    } catch (error) {
      this.logger.error(`Failed to get analysis status: ${error.message}`);
      throw error;
    }
  }

  async getAnalysisResults(analysisId: string): Promise<AnalysisResult[]> {
    try {
      const response = await firstValueFrom(
        this.httpService.get(`${this.baseUrl}/analysis/${analysisId}/results`).pipe(
          timeout(this.timeout),
          catchError(this.handleError),
        ),
      );

      return response.data;
    } catch (error) {
      this.logger.error(`Failed to get analysis results: ${error.message}`);
      throw error;
    }
  }

  async getMatchSummary(analysisId: string): Promise<MatchSummary> {
    try {
      const response = await firstValueFrom(
        this.httpService.get(`${this.baseUrl}/analysis/${analysisId}/summary`).pipe(
          timeout(this.timeout),
          catchError(this.handleError),
        ),
      );

      return response.data;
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
      const response = await firstValueFrom(
        this.httpService.get(`${this.baseUrl}/analysis/${analysisId}/tactical-insights`).pipe(
          timeout(this.timeout),
          catchError(this.handleError),
        ),
      );

      return response.data;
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
      const response = await firstValueFrom(
        this.httpService.get(`${this.baseUrl}/analysis/${analysisId}/performance-metrics`).pipe(
          timeout(this.timeout),
          catchError(this.handleError),
        ),
      );

      return response.data;
    } catch (error) {
      this.logger.error(`Failed to get performance metrics: ${error.message}`);
      throw error;
    }
  }

  async getRichAnalysisData(analysisId: string): Promise<RichAnalysisData> {
    try {
      const response = await firstValueFrom(
        this.httpService.get(`${this.baseUrl}/api/analysis/${analysisId}/rich-data`).pipe(
          timeout(this.timeout),
          catchError(this.handleError),
        ),
      );

      return response.data;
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
      const response = await firstValueFrom(
        this.httpService.get(`${this.baseUrl}/analyses`).pipe(
          timeout(this.timeout),
          catchError(this.handleError),
        ),
      );

      return response.data;
    } catch (error) {
      this.logger.error(`Failed to list analyses: ${error.message}`);
      throw error;
    }
  }

  // DNA Analysis endpoints
  async analyzeTeamDNA(teamId: string, matchHistory: any[]): Promise<{
    message: string;
    team_id: string;
    matches_analyzed: number;
    estimated_completion: string;
    analysis_id: string;
  }> {
    try {
      const response = await firstValueFrom(
        this.httpService.post(`${this.baseUrl}/dna/team/${teamId}/analyze-dna`, {
          match_history: matchHistory,
        }).pipe(
          timeout(this.timeout),
          catchError(this.handleError),
        ),
      );

      return response.data;
    } catch (error) {
      this.logger.error(`Failed to analyze team DNA: ${error.message}`);
      throw error;
    }
  }

  async getTeamDNA(teamId: string): Promise<any> {
    try {
      const response = await firstValueFrom(
        this.httpService.get(`${this.baseUrl}/dna/team/${teamId}/dna`).pipe(
          timeout(this.timeout),
          catchError(this.handleError),
        ),
      );

      return response.data;
    } catch (error) {
      this.logger.error(`Failed to get team DNA: ${error.message}`);
      throw error;
    }
  }

  async getTeamDNASummary(teamId: string): Promise<any> {
    try {
      const response = await firstValueFrom(
        this.httpService.get(`${this.baseUrl}/dna/team/${teamId}/dna/summary`).pipe(
          timeout(this.timeout),
          catchError(this.handleError),
        ),
      );

      return response.data;
    } catch (error) {
      this.logger.error(`Failed to get team DNA summary: ${error.message}`);
      throw error;
    }
  }

  // Simulation endpoints
  async startSimulation(simulationData: any): Promise<{
    simulation_id: string;
    message: string;
    estimated_completion: string;
  }> {
    try {
      const response = await firstValueFrom(
        this.httpService.post(`${this.baseUrl}/simulation/start`, simulationData).pipe(
          timeout(this.timeout),
          catchError(this.handleError),
        ),
      );

      return response.data;
    } catch (error) {
      this.logger.error(`Failed to start simulation: ${error.message}`);
      throw error;
    }
  }

  async getSimulationStatus(simulationId: string): Promise<any> {
    try {
      const response = await firstValueFrom(
        this.httpService.get(`${this.baseUrl}/simulation/${simulationId}/status`).pipe(
          timeout(this.timeout),
          catchError(this.handleError),
        ),
      );

      return response.data;
    } catch (error) {
      this.logger.error(`Failed to get simulation status: ${error.message}`);
      throw error;
    }
  }

  async getSimulationResults(simulationId: string): Promise<any> {
    try {
      const response = await firstValueFrom(
        this.httpService.get(`${this.baseUrl}/simulation/${simulationId}/results`).pipe(
          timeout(this.timeout),
          catchError(this.handleError),
        ),
      );

      return response.data;
    } catch (error) {
      this.logger.error(`Failed to get simulation results: ${error.message}`);
      throw error;
    }
  }

  private handleError = (error: AxiosError) => {
    this.logger.error(`Python API error: ${error.message}`);
    
    if (error.response) {
      // The request was made and the server responded with a status code
      // that falls out of the range of 2xx
      const status = error.response.status;
      const message = (error.response?.data as any)?.message || error.message;
      
      throw new HttpException(
        `Python API error: ${message}`,
        status,
      );
    } else if (error.request) {
      // The request was made but no response was received
      throw new HttpException(
        'Python API is not responding',
        HttpStatus.SERVICE_UNAVAILABLE,
      );
    } else {
      // Something happened in setting up the request that triggered an Error
      throw new HttpException(
        `Request setup error: ${error.message}`,
        HttpStatus.INTERNAL_SERVER_ERROR,
      );
    }
  };
}
