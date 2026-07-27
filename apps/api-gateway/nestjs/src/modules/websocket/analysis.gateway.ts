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
import { JwtService } from '@nestjs/jwt';
import { Server, Socket } from 'socket.io';
import { PrismaService } from '../../common/prisma/prisma.service';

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

  constructor(
    private readonly jwtService: JwtService,
    private readonly prisma: PrismaService,
  ) {}

  async handleConnection(client: Socket) {
    const userId = await this.authenticateClient(client);
    if (!userId) {
      this.logger.warn(`Unauthorized WS connection rejected: ${client.id}`);
      client.emit('error', { message: 'Unauthorized' });
      client.disconnect(true);
      return;
    }

    client.data.userId = userId;
    const analysisId = this.resolveAnalysisId(client);
    if (analysisId) {
      const allowed = await this.canAccessAnalysis(analysisId, userId);
      if (!allowed) {
        this.logger.warn(`WS client ${client.id} denied room ${analysisId}`);
        client.emit('error', { message: 'Forbidden' });
        client.disconnect(true);
        return;
      }
      client.join(analysisId);
      this.logger.log(`Client ${client.id} joined analysis room ${analysisId}`);
    } else {
      this.logger.log(`Client connected: ${client.id} (user ${userId})`);
    }
  }

  handleDisconnect(client: Socket) {
    this.logger.log(`Client disconnected: ${client.id}`);
  }

  onApplicationShutdown() {
    if (this.server && typeof this.server.close === 'function') {
      this.server.close();
      this.logger.log('WebSocket server closed');
    }
  }

  @SubscribeMessage('join')
  async handleJoin(
    @ConnectedSocket() client: Socket,
    @MessageBody() body: { analysisId?: string },
  ) {
    const userId = client.data?.userId as string | undefined;
    if (!userId) {
      return { ok: false, error: 'Unauthorized' };
    }

    const analysisId = body?.analysisId ?? this.resolveAnalysisId(client);
    if (!analysisId) {
      return { ok: false, error: 'analysisId required' };
    }

    const allowed = await this.canAccessAnalysis(analysisId, userId);
    if (!allowed) {
      return { ok: false, error: 'Forbidden' };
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

  private async authenticateClient(client: Socket): Promise<string | null> {
    const raw =
      (typeof client.handshake.auth?.token === 'string' && client.handshake.auth.token) ||
      (typeof client.handshake.query?.token === 'string' && client.handshake.query.token) ||
      this.extractBearer(client.handshake.headers?.authorization);

    if (!raw) {
      return null;
    }

    try {
      const payload = await this.jwtService.verifyAsync<{ sub?: string; id?: string }>(raw);
      return payload.sub || payload.id || null;
    } catch {
      return null;
    }
  }

  private extractBearer(header?: string): string | null {
    if (!header || !header.startsWith('Bearer ')) {
      return null;
    }
    return header.slice(7).trim() || null;
  }

  private async canAccessAnalysis(analysisId: string, userId: string): Promise<boolean> {
    const analysis = await this.prisma.analysis.findFirst({
      where: {
        id: analysisId,
        OR: [
          { userId },
          { isPublic: true },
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
      select: { id: true },
    });
    return !!analysis;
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
