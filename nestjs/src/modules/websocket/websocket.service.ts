import { Injectable, Logger } from '@nestjs/common';
import { WebsocketGateway } from './websocket.gateway';

@Injectable()
export class WebsocketService {
  private readonly logger = new Logger(WebsocketService.name);

  constructor(private readonly websocketGateway: WebsocketGateway) {}

  // Analysis notifications
  notifyAnalysisStarted(analysisId: string, filename: string) {
    this.websocketGateway.notifyAnalysisStarted(analysisId, filename);
  }

  notifyAnalysisStatusUpdate(analysisId: string, status: any) {
    this.websocketGateway.notifyAnalysisStatusUpdate(analysisId, status);
  }

  notifyAnalysisProgress(analysisId: string, status: any) {
    this.websocketGateway.notifyAnalysisProgress(analysisId, status);
  }

  notifyAnalysisCompleted(analysisId: string, status: any) {
    this.websocketGateway.notifyAnalysisCompleted(analysisId, status);
  }

  notifyAnalysisError(analysisId: string, error: string) {
    this.websocketGateway.notifyAnalysisError(analysisId, error);
  }

  // DNA Analysis notifications
  notifyDNAAnalysisStarted(teamId: string, analysisId: string) {
    this.websocketGateway.notifyDNAAnalysisStarted(teamId, analysisId);
  }

  notifyDNAAnalysisCompleted(teamId: string, analysisId: string) {
    this.websocketGateway.notifyDNAAnalysisCompleted(teamId, analysisId);
  }

  // Simulation notifications
  notifySimulationStarted(simulationId: string) {
    this.websocketGateway.notifySimulationStarted(simulationId);
  }

  notifySimulationProgress(simulationId: string, progress: number, status: string) {
    this.websocketGateway.notifySimulationProgress(simulationId, progress, status);
  }

  notifySimulationCompleted(simulationId: string, results: any) {
    this.websocketGateway.notifySimulationCompleted(simulationId, results);
  }

  // Statistics
  getConnectedClientsCount(): number {
    return this.websocketGateway.getConnectedClientsCount();
  }

  getConnectedClientIds(): string[] {
    return this.websocketGateway.getConnectedClientIds();
  }
}
