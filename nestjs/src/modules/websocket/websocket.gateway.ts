import {
  WebSocketGateway,
  WebSocketServer,
  SubscribeMessage,
  MessageBody,
  ConnectedSocket,
  OnGatewayConnection,
  OnGatewayDisconnect,
} from '@nestjs/websockets';
import { Server, Socket } from 'socket.io';
import { Logger } from '@nestjs/common';
import { AnalysisStatus } from '../../common/python-api/python-api.service';

@WebSocketGateway({
  cors: {
    origin: ['http://localhost:3000', 'http://localhost:3001', 'http://localhost:3002'],
    credentials: true,
  },
  namespace: '/analysis',
})
export class WebsocketGateway implements OnGatewayConnection, OnGatewayDisconnect {
  @WebSocketServer()
  server: Server;

  private readonly logger = new Logger(WebsocketGateway.name);
  private connectedClients = new Map<string, Socket>();

  handleConnection(client: Socket) {
    this.logger.log(`Client connected: ${client.id}`);
    this.connectedClients.set(client.id, client);
    
    // Send welcome message
    client.emit('connected', {
      message: 'Connected to Football Analysis WebSocket',
      clientId: client.id,
      timestamp: new Date().toISOString(),
    });
  }

  handleDisconnect(client: Socket) {
    this.logger.log(`Client disconnected: ${client.id}`);
    this.connectedClients.delete(client.id);
  }

  @SubscribeMessage('join-analysis')
  handleJoinAnalysis(
    @MessageBody() data: { analysisId: string },
    @ConnectedSocket() client: Socket,
  ) {
    const { analysisId } = data;
    this.logger.log(`Client ${client.id} joined analysis room: ${analysisId}`);
    
    client.join(`analysis-${analysisId}`);
    client.emit('joined-analysis', {
      analysisId,
      message: `Joined analysis room: ${analysisId}`,
    });
  }

  @SubscribeMessage('leave-analysis')
  handleLeaveAnalysis(
    @MessageBody() data: { analysisId: string },
    @ConnectedSocket() client: Socket,
  ) {
    const { analysisId } = data;
    this.logger.log(`Client ${client.id} left analysis room: ${analysisId}`);
    
    client.leave(`analysis-${analysisId}`);
    client.emit('left-analysis', {
      analysisId,
      message: `Left analysis room: ${analysisId}`,
    });
  }

  @SubscribeMessage('ping')
  handlePing(@ConnectedSocket() client: Socket) {
    client.emit('pong', {
      timestamp: new Date().toISOString(),
    });
  }

  // Analysis event notifications
  notifyAnalysisStarted(analysisId: string, filename: string) {
    this.logger.log(`Notifying analysis started: ${analysisId}`);
    this.server.to(`analysis-${analysisId}`).emit('analysis-started', {
      analysisId,
      filename,
      message: 'Analysis started',
      timestamp: new Date().toISOString(),
    });
  }

  notifyAnalysisStatusUpdate(analysisId: string, status: AnalysisStatus) {
    this.logger.log(`Notifying analysis status update: ${analysisId} - ${status.status}`);
    this.server.to(`analysis-${analysisId}`).emit('analysis-status-update', {
      analysisId,
      status,
      timestamp: new Date().toISOString(),
    });
  }

  notifyAnalysisProgress(analysisId: string, status: AnalysisStatus) {
    this.logger.log(`Notifying analysis progress: ${analysisId} - ${status.progress}%`);
    this.server.to(`analysis-${analysisId}`).emit('analysis-progress', {
      analysisId,
      progress: status.progress,
      status: status.status,
      currentFrame: status.current_frame,
      totalFrames: status.total_frames,
      timestamp: new Date().toISOString(),
    });
  }

  notifyAnalysisCompleted(analysisId: string, status: AnalysisStatus) {
    this.logger.log(`Notifying analysis completed: ${analysisId}`);
    this.server.to(`analysis-${analysisId}`).emit('analysis-completed', {
      analysisId,
      status,
      message: 'Analysis completed successfully',
      timestamp: new Date().toISOString(),
    });
  }

  notifyAnalysisError(analysisId: string, error: string) {
    this.logger.error(`Notifying analysis error: ${analysisId} - ${error}`);
    this.server.to(`analysis-${analysisId}`).emit('analysis-error', {
      analysisId,
      error,
      message: 'Analysis encountered an error',
      timestamp: new Date().toISOString(),
    });
  }

  // DNA Analysis notifications
  notifyDNAAnalysisStarted(teamId: string, analysisId: string) {
    this.logger.log(`Notifying DNA analysis started: ${teamId}`);
    this.server.to(`dna-${teamId}`).emit('dna-analysis-started', {
      teamId,
      analysisId,
      message: 'DNA analysis started',
      timestamp: new Date().toISOString(),
    });
  }

  notifyDNAAnalysisCompleted(teamId: string, analysisId: string) {
    this.logger.log(`Notifying DNA analysis completed: ${teamId}`);
    this.server.to(`dna-${teamId}`).emit('dna-analysis-completed', {
      teamId,
      analysisId,
      message: 'DNA analysis completed',
      timestamp: new Date().toISOString(),
    });
  }

  // Simulation notifications
  notifySimulationStarted(simulationId: string) {
    this.logger.log(`Notifying simulation started: ${simulationId}`);
    this.server.to(`simulation-${simulationId}`).emit('simulation-started', {
      simulationId,
      message: 'Simulation started',
      timestamp: new Date().toISOString(),
    });
  }

  notifySimulationProgress(simulationId: string, progress: number, status: string) {
    this.logger.log(`Notifying simulation progress: ${simulationId} - ${progress}%`);
    this.server.to(`simulation-${simulationId}`).emit('simulation-progress', {
      simulationId,
      progress,
      status,
      timestamp: new Date().toISOString(),
    });
  }

  notifySimulationCompleted(simulationId: string, results: any) {
    this.logger.log(`Notifying simulation completed: ${simulationId}`);
    this.server.to(`simulation-${simulationId}`).emit('simulation-completed', {
      simulationId,
      results,
      message: 'Simulation completed',
      timestamp: new Date().toISOString(),
    });
  }

  // Get connected clients count
  getConnectedClientsCount(): number {
    return this.connectedClients.size;
  }

  // Get all connected client IDs
  getConnectedClientIds(): string[] {
    return Array.from(this.connectedClients.keys());
  }
}
