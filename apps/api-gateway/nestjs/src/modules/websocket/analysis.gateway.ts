import {
  WebSocketGateway,
  WebSocketServer,
  OnGatewayConnection,
  OnGatewayDisconnect,
  SubscribeMessage,
  MessageBody,
  ConnectedSocket,
} from '@nestjs/websockets';
import { Logger, OnApplicationShutdown } from '@nestjs/common';
import { Server, Socket } from 'socket.io';

export type AnalysisProgressStage = 'upload' | 'processing' | 'complete' | 'failed';

export interface AnalysisProgressPayload {
  analysisId: string;
  status: string;
  progress: number;
  stage: AnalysisProgressStage;
  message?: string;
}

function resolveWebSocketCorsOrigins(): string[] | ((origin: string, callback: (err: Error | null, allow?: boolean) => void) => void) {
  const configured = process.env.CORS_ORIGINS?.split(',').map((o) => o.trim()).filter(Boolean);
  const defaults = [
    'http://localhost:3000',
    'http://localhost:3001',
    'http://localhost:3002',
    'https://football-analysis-frontend.vercel.app',
  ];
  const origins = configured?.length ? configured : defaults;
  const nodeEnv = process.env.NODE_ENV || 'development';

  if (nodeEnv === 'development') {
    return (origin: string, callback: (err: Error | null, allow?: boolean) => void) => {
      if (!origin || origins.includes(origin) || origin.startsWith('http://localhost:')) {
        callback(null, true);
        return;
      }
      callback(new Error('Not allowed by CORS'), false);
    };
  }

  return origins;
}

@WebSocketGateway({
  cors: {
    origin: resolveWebSocketCorsOrigins(),
    credentials: true,
  },
  namespace: '/analysis',
})
export class AnalysisGateway implements OnGatewayConnection, OnGatewayDisconnect, OnApplicationShutdown {
  @WebSocketServer()
  server: Server;

  private readonly logger = new Logger(AnalysisGateway.name);

  handleConnection(client: Socket) {
    const analysisId = this.resolveAnalysisId(client);
    if (analysisId) {
      client.join(analysisId);
      this.logger.log(`Client ${client.id} joined analysis room ${analysisId}`);
    } else {
      this.logger.log(`Client connected: ${client.id}`);
    }
  }

  handleDisconnect(client: Socket) {
    this.logger.log(`Client disconnected: ${client.id}`);
  }

  onApplicationShutdown() {
    if (this.server) {
      this.server.close();
      this.logger.log('WebSocket server closed');
    }
  }

  @SubscribeMessage('join')
  handleJoin(
    @ConnectedSocket() client: Socket,
    @MessageBody() body: { analysisId?: string },
  ) {
    const analysisId = body?.analysisId ?? this.resolveAnalysisId(client);
    if (!analysisId) {
      return { ok: false, error: 'analysisId required' };
    }
    client.join(analysisId);
    this.logger.log(`Client ${client.id} subscribed to analysis ${analysisId}`);
    return { ok: true, analysisId };
  }

  @SubscribeMessage('subscribe')
  handleSubscribe(
    @ConnectedSocket() client: Socket,
    @MessageBody() body: { analysisId?: string },
  ) {
    return this.handleJoin(client, body);
  }

  emitAnalysisProgress(analysisId: string, payload: AnalysisProgressPayload) {
    const message = this.buildMessage(payload);
    this.server?.to(analysisId).emit('message', message);
    this.server?.to(analysisId).emit('progress', message);
  }

  emitAnalysisCompleted(analysisId: string, payload: Record<string, unknown> = {}) {
    const message = {
      type: 'analysis_completed',
      data: {
        analysisId,
        status: 'completed',
        progress: 100,
        stage: 'complete' as AnalysisProgressStage,
        ...payload,
      },
      timestamp: new Date().toISOString(),
    };
    this.server?.to(analysisId).emit('message', message);
    this.server?.to(analysisId).emit('progress', message);
  }

  emitAnalysisFailed(analysisId: string, errorMessage: string) {
    const message = this.buildMessage({
      analysisId,
      status: 'failed',
      progress: 0,
      stage: 'failed',
      message: errorMessage,
    });
    this.server?.to(analysisId).emit('message', message);
    this.server?.to(analysisId).emit('progress', message);
  }

  private buildMessage(payload: AnalysisProgressPayload) {
    const type =
      payload.stage === 'complete'
        ? 'analysis_completed'
        : payload.stage === 'failed'
          ? 'analysis_failed'
          : 'analysis_progress';

    return {
      type,
      data: payload,
      timestamp: new Date().toISOString(),
    };
  }

  private resolveAnalysisId(client: Socket): string | undefined {
    const fromQuery = client.handshake.query.analysisId;
    if (typeof fromQuery === 'string' && fromQuery.length > 0) {
      return fromQuery;
    }
    if (Array.isArray(fromQuery) && fromQuery[0]) {
      return fromQuery[0];
    }
    return undefined;
  }
}
