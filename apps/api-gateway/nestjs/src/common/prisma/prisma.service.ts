import { Injectable, OnModuleInit, OnModuleDestroy, Logger } from '@nestjs/common';
import { PrismaClient } from '@prisma/client';

/**
 * Neon’s PgBouncer pooler closes idle TCP connections. Prisma’s default pool
 * (often ~num CPUs * 2 + 1) is too large for serverless Postgres and logs
 * `Error { kind: Closed }` when those sockets are dropped. Keep the pool small
 * and mark pgbouncer mode so prepared statements are disabled.
 */
function resolveDatabaseUrl(): string | undefined {
  const raw = process.env.DATABASE_URL;
  if (!raw) return undefined;

  try {
    const url = new URL(raw);
    const isNeonPooler =
      url.hostname.includes('neon.tech') && url.hostname.includes('pooler');
    if (!isNeonPooler) return raw;

    if (!url.searchParams.has('pgbouncer')) {
      url.searchParams.set('pgbouncer', 'true');
    }
    if (!url.searchParams.has('connection_limit')) {
      url.searchParams.set('connection_limit', '3');
    }
    if (!url.searchParams.has('connect_timeout')) {
      url.searchParams.set('connect_timeout', '15');
    }
    if (!url.searchParams.has('pool_timeout')) {
      url.searchParams.set('pool_timeout', '20');
    }
    return url.toString();
  } catch {
    return raw;
  }
}

@Injectable()
export class PrismaService extends PrismaClient implements OnModuleInit, OnModuleDestroy {
  private readonly logger = new Logger(PrismaService.name);
  public isConnected: boolean = false;

  constructor() {
    const datasourceUrl = resolveDatabaseUrl();
    super({
      datasources: datasourceUrl ? { db: { url: datasourceUrl } } : undefined,
      log:
        process.env.NODE_ENV === 'development'
          ? ['error', 'warn']
          : ['error'],
    });
  }

  async onModuleInit() {
    this.logger.log('Connecting to database...');
    try {
      await this.$connect();
      this.isConnected = true;
      this.logger.log('Database connected successfully');
    } catch (err) {
      this.isConnected = false;
      this.logger.warn(`Database connection failed: ${(err as Error).message}. Continuing in degraded/offline mode.`);
    }
  }

  async onModuleDestroy() {
    this.logger.log('Disconnecting from database...');
    await this.$disconnect();
    this.logger.log('Database disconnected');
  }

  async enableShutdownHooks(app: any) {
    process.on('beforeExit', async () => {
      await app.close();
    });
  }
}
