import { Injectable, Logger } from '@nestjs/common';
import { PythonApiService } from '../../common/python-api/python-api.service';
import { WebsocketService } from '../websocket/websocket.service';

@Injectable()
export class DnaService {
  private readonly logger = new Logger(DnaService.name);

  constructor(
    private readonly pythonApiService: PythonApiService,
    private readonly websocketService: WebsocketService,
  ) {}

  async analyzeTeamDNA(teamId: string, matchHistory: any[]): Promise<{
    message: string;
    team_id: string;
    matches_analyzed: number;
    estimated_completion: string;
    analysis_id: string;
  }> {
    try {
      this.logger.log(`Starting DNA analysis for team: ${teamId}`);
      
      const result = await this.pythonApiService.analyzeTeamDNA(teamId, matchHistory);
      
      // Notify WebSocket clients about DNA analysis start
      this.websocketService.notifyDNAAnalysisStarted(teamId, result.analysis_id);
      
      // Start monitoring DNA analysis progress
      this.monitorDNAAnalysisProgress(teamId, result.analysis_id);
      
      return result;
    } catch (error) {
      this.logger.error(`Failed to analyze team DNA: ${error.message}`);
      throw error;
    }
  }

  async getTeamDNA(teamId: string): Promise<any> {
    try {
      const dna = await this.pythonApiService.getTeamDNA(teamId);
      return dna;
    } catch (error) {
      this.logger.error(`Failed to get team DNA: ${error.message}`);
      throw error;
    }
  }

  async getTeamDNASummary(teamId: string): Promise<any> {
    try {
      const summary = await this.pythonApiService.getTeamDNASummary(teamId);
      return summary;
    } catch (error) {
      this.logger.error(`Failed to get team DNA summary: ${error.message}`);
      throw error;
    }
  }

  private async monitorDNAAnalysisProgress(teamId: string, analysisId: string): Promise<void> {
    // This would monitor the DNA analysis progress similar to video analysis
    // For now, we'll just notify completion after a simulated delay
    setTimeout(() => {
      this.websocketService.notifyDNAAnalysisCompleted(teamId, analysisId);
    }, 30000); // 30 seconds simulated processing time
  }
}
