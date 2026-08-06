import {
  WebSocketGateway,
  WebSocketServer,
  OnGatewayConnection,
  OnGatewayDisconnect,
  SubscribeMessage,
  MessageBody,
  ConnectedSocket,
} from '@nestjs/websockets';
import { Logger } from '@nestjs/common';
import { JwtService } from '@nestjs/jwt';
import { Server, Socket } from 'socket.io';
import { PrismaService } from '../../common/prisma/prisma.service';

function resolveWebSocketCorsOrigins():
  | string[]
  | ((origin: string, callback: (err: Error | null, allow?: boolean) => void) => void) {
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
  namespace: '/collaboration',
})
export class CollaborationGateway implements OnGatewayConnection, OnGatewayDisconnect {
  @WebSocketServer()
  server: Server;

  private readonly logger = new Logger(CollaborationGateway.name);

  constructor(
    private readonly jwtService: JwtService,
    private readonly prisma: PrismaService,
  ) {}

  async handleConnection(client: Socket) {
    const userId = await this.authenticateClient(client);
    if (!userId) {
      client.emit('error', { message: 'Unauthorized' });
      client.disconnect(true);
      return;
    }
    client.data.userId = userId;
    const analysisId = this.resolveAnalysisId(client);
    if (analysisId) {
      const allowed = await this.canAccessAnalysis(analysisId, userId);
      if (!allowed) {
        client.emit('error', { message: 'Forbidden' });
        client.disconnect(true);
        return;
      }
      client.join(this.room(analysisId));
    }
  }

  handleDisconnect(client: Socket) {
    const analysisId = this.resolveAnalysisId(client);
    const userId = client.data?.userId as string | undefined;
    if (analysisId && userId) {
      this.server?.to(this.room(analysisId)).emit('presence', {
        type: 'collaborator_left',
        data: { userId, analysisId },
        timestamp: new Date().toISOString(),
      });
    }
  }

  @SubscribeMessage('join')
  async handleJoin(
    @ConnectedSocket() client: Socket,
    @MessageBody() body: { analysisId?: string; userId?: string },
  ) {
    const userId = client.data?.userId as string | undefined;
    if (!userId) return { ok: false, error: 'Unauthorized' };

    const analysisId = body?.analysisId ?? this.resolveAnalysisId(client);
    if (!analysisId) return { ok: false, error: 'analysisId required' };

    const allowed = await this.canAccessAnalysis(analysisId, userId);
    if (!allowed) return { ok: false, error: 'Forbidden' };

    client.join(this.room(analysisId));
    client.data.analysisId = analysisId;

    const user = await this.prisma.user.findUnique({
      where: { id: userId },
      select: { username: true, firstName: true },
    });
    const username = user?.username || user?.firstName || 'User';

    this.server?.to(this.room(analysisId)).emit('presence', {
      type: 'collaborator_joined',
      data: { userId, username, analysisId },
      timestamp: new Date().toISOString(),
    });

    return { ok: true, analysisId };
  }

  @SubscribeMessage('leave')
  handleLeave(
    @ConnectedSocket() client: Socket,
    @MessageBody() body: { analysisId?: string; userId?: string },
  ) {
    const analysisId =
      body?.analysisId ?? (client.data?.analysisId as string | undefined) ?? this.resolveAnalysisId(client);
    const userId = (client.data?.userId as string | undefined) || body?.userId;
    if (analysisId) {
      client.leave(this.room(analysisId));
      if (userId) {
        this.server?.to(this.room(analysisId)).emit('presence', {
          type: 'collaborator_left',
          data: { userId, analysisId },
          timestamp: new Date().toISOString(),
        });
      }
    }
    return { ok: true };
  }

  @SubscribeMessage('message')
  async handleMessage(
    @ConnectedSocket() client: Socket,
    @MessageBody()
    body: {
      type?: string;
      data?: Record<string, unknown>;
      timestamp?: string;
    },
  ) {
    const userId = client.data?.userId as string | undefined;
    if (!userId) return { ok: false };

    const data = body?.data ?? {};
    const analysisId =
      (data.analysisId as string | undefined) ||
      (client.data?.analysisId as string | undefined) ||
      this.resolveAnalysisId(client);
    if (!analysisId) return { ok: false };

    const allowed = await this.canAccessAnalysis(analysisId, userId);
    if (!allowed) return { ok: false, error: 'Forbidden' };

    const type = body?.type || 'message';
    const user = await this.prisma.user.findUnique({
      where: { id: userId },
      select: { username: true, firstName: true },
    });
    const username = user?.username || user?.firstName || 'User';

    const envelope = {
      type,
      data: {
        ...data,
        analysisId,
        userId,
        username,
        id: data.id ?? `${Date.now()}`,
        timestamp: body?.timestamp || new Date().toISOString(),
      },
      timestamp: new Date().toISOString(),
    };

    if (type === 'add_comment') {
      envelope.type = 'comment_added';
      this.server?.to(this.room(analysisId)).emit('comment', envelope);
      this.server?.to(this.room(analysisId)).emit('message', envelope);
    } else if (type === 'delete_comment') {
      envelope.type = 'comment_deleted';
      this.server?.to(this.room(analysisId)).emit('comment', envelope);
      this.server?.to(this.room(analysisId)).emit('message', envelope);
    } else if (type === 'cursor_moved') {
      this.server?.to(this.room(analysisId)).emit('message', envelope);
    } else {
      this.server?.to(this.room(analysisId)).emit('message', envelope);
    }

    return { ok: true };
  }

  private room(analysisId: string) {
    return `collab:${analysisId}`;
  }

  private async authenticateClient(client: Socket): Promise<string | null> {
    const raw =
      (typeof client.handshake.auth?.token === 'string' && client.handshake.auth.token) ||
      (typeof client.handshake.query?.token === 'string' && client.handshake.query.token) ||
      this.extractBearer(client.handshake.headers?.authorization);

    if (!raw) return null;

    try {
      const payload = await this.jwtService.verifyAsync<{ sub?: string; id?: string }>(raw);
      return payload.sub || payload.id || null;
    } catch {
      return null;
    }
  }

  private extractBearer(header?: string): string | null {
    if (!header || !header.startsWith('Bearer ')) return null;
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

  private resolveAnalysisId(client: Socket): string | undefined {
    const fromQuery = client.handshake.query.analysisId;
    if (typeof fromQuery === 'string' && fromQuery.length > 0) return fromQuery;
    if (Array.isArray(fromQuery) && fromQuery[0]) return fromQuery[0];
    if (typeof client.data?.analysisId === 'string') return client.data.analysisId;
    return undefined;
  }
}
