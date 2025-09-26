import { Injectable, Logger } from '@nestjs/common';
import { PythonApiService } from '../../common/python-api/python-api.service';
import { WebsocketService } from '../websocket/websocket.service';

@Injectable()
export class SimulationService {
  private readonly logger = new Logger(SimulationService.name);

  constructor(
    private readonly pythonApiService: PythonApiService,
    private readonly websocketService: WebsocketService,
  ) {}

  async startSimulation(simulationData: any): Promise<{
    simulation_id: string;
    message: string;
    estimated_completion: string;
  }> {
    try {
      this.logger.log(`Starting simulation: ${JSON.stringify(simulationData)}`);
      
      const result = await this.pythonApiService.startSimulation(simulationData);
      
      // Notify WebSocket clients about simulation start
      this.websocketService.notifySimulationStarted(result.simulation_id);
      
      // Start monitoring simulation progress
      this.monitorSimulationProgress(result.simulation_id);
      
      return result;
    } catch (error) {
      this.logger.error(`Failed to start simulation: ${error.message}`);
      throw error;
    }
  }

  async getSimulationStatus(simulationId: string): Promise<any> {
    try {
      const status = await this.pythonApiService.getSimulationStatus(simulationId);
      return status;
    } catch (error) {
      this.logger.error(`Failed to get simulation status: ${error.message}`);
      throw error;
    }
  }

  async getSimulationResults(simulationId: string): Promise<any> {
    try {
      const results = await this.pythonApiService.getSimulationResults(simulationId);
      return results;
    } catch (error) {
      this.logger.error(`Failed to get simulation results: ${error.message}`);
      throw error;
    }
  }

  private async monitorSimulationProgress(simulationId: string): Promise<void> {
    const checkProgress = async () => {
      try {
        const status = await this.pythonApiService.getSimulationStatus(simulationId);
        
        // Notify WebSocket clients about progress updates
        this.websocketService.notifySimulationProgress(
          simulationId,
          status.progress || 0,
          status.status || 'processing'
        );
        
        if (status.status === 'completed' || status.status === 'failed') {
          this.logger.log(`Simulation ${simulationId} completed with status: ${status.status}`);
          
          // Get results if completed
          if (status.status === 'completed') {
            const results = await this.pythonApiService.getSimulationResults(simulationId);
            this.websocketService.notifySimulationCompleted(simulationId, results);
          }
          return;
        }
        
        // Continue monitoring if still in progress
        if (status.status === 'processing' || status.status === 'queued') {
          setTimeout(checkProgress, 3000); // Check every 3 seconds
        }
      } catch (error) {
        this.logger.error(`Error monitoring simulation progress: ${error.message}`);
      }
    };
    
    // Start monitoring after a short delay
    setTimeout(checkProgress, 1000);
  }
}
