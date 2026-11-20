import { NestFactory } from '@nestjs/core';
import { INestApplication, Logger, ValidationPipe } from '@nestjs/common';
import { SwaggerModule, DocumentBuilder } from '@nestjs/swagger';
import { ConfigService } from '@nestjs/config';
import helmet from 'helmet';
import { randomUUID } from 'crypto';
import { AppModule } from './app.module';
import { LoggingInterceptor } from './common/interceptors/logging.interceptor';
import { TransformInterceptor } from './common/interceptors/transform.interceptor';
import { HttpExceptionFilter } from './common/filters/http-exception.filter';
import { PrismaService } from './common/prisma/prisma.service';
import { initSentry } from './common/observability/sentry';

/**
 * Builds and configures the Nest application without listening.
 * Shared by the long-running server (bootstrap below) and the Vercel
 * serverless entry (src/serverless.ts).
 */
export async function createApp(options: { serverless?: boolean } = {}): Promise<INestApplication> {
  await initSentry();

  const app = await NestFactory.create(AppModule, { rawBody: true });
  const configService = app.get(ConfigService);
  const logger = new Logger('Bootstrap');

  if (!options.serverless) {
    app.enableShutdownHooks();
    const prismaService = app.get(PrismaService);
    await prismaService.enableShutdownHooks(app);
  }

  // Request correlation — ensure every request has X-Request-Id early
  app.use((req: any, res: any, next: () => void) => {
    const incoming = req.headers['x-request-id'];
    const requestId =
      (typeof incoming === 'string' && incoming.length > 0
        ? incoming
        : Array.isArray(incoming) && incoming[0]
          ? incoming[0]
          : null) ?? randomUUID();
    req.requestId = requestId;
    res.setHeader('X-Request-Id', requestId);
    next();
  });

  if (!options.serverless) {
  const shutdown = async (signal: string) => {
    logger.log(`${signal} received — closing HTTP server and connections`);
    try {
      await app.close();
      logger.log('Application shut down gracefully');
    } catch (error) {
      logger.error(`Error during shutdown: ${(error as Error).message}`);
      process.exit(1);
    }
  };

  process.on('SIGTERM', () => void shutdown('SIGTERM'));
  process.on('SIGINT', () => void shutdown('SIGINT'));
  }

  app.use(helmet({
    contentSecurityPolicy: {
      directives: {
        defaultSrc: ["'self'"],
        styleSrc: ["'self'", "'unsafe-inline'"],
        // Swagger UI boots from an inline script. Without this the docs page is blank.
        scriptSrc: ["'self'", "'unsafe-inline'"],
        imgSrc: ["'self'", 'data:', 'https:'],
      },
    },
    crossOriginEmbedderPolicy: false,
  }));

  app.useGlobalInterceptors(
    new LoggingInterceptor(),
    new TransformInterceptor(),
  );

  app.useGlobalFilters(new HttpExceptionFilter());

  // Global validation pipe
  app.useGlobalPipes(
    new ValidationPipe({
      whitelist: true,
      forbidNonWhitelisted: true,
      transform: true,
      transformOptions: {
        enableImplicitConversion: true,
      },
    }),
  );

  // CORS configuration
  const corsOriginPattern = configService.get<string>('CORS_ORIGIN_PATTERN');
  const corsOriginRegex = corsOriginPattern ? new RegExp(corsOriginPattern) : null;
  const corsOrigins = configService.get('CORS_ORIGINS')?.split(',').map((o: string) => o.trim()) || [
    'http://localhost:3000',
    'http://localhost:3001',
    'http://localhost:3002',
    'https://football-analysis-frontend.vercel.app',
  ];

  app.enableCors({
    origin: (origin, callback) => {
      // Allow requests with no origin (like mobile apps or curl requests)
      if (!origin) return callback(null, true);

      // Check if origin is in allowed list
      if (corsOrigins.includes(origin)) {
        return callback(null, true);
      }

      // Optional regex (e.g. Vercel preview deployments of the frontend)
      if (corsOriginRegex?.test(origin)) {
        return callback(null, true);
      }

      // In development, allow localhost
      const nodeEnv = configService.get('NODE_ENV') || 'development';
      if (nodeEnv === 'development' && origin && origin.startsWith('http://localhost:')) {
        return callback(null, true);
      }

      return callback(new Error('Not allowed by CORS'), false);
    },
    credentials: true,
    methods: ['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'OPTIONS'],
    // Must include every header the frontend request interceptor may send
    // (see football-analysis-frontend src/lib/api/client.ts).
    allowedHeaders: [
      'Content-Type',
      'Authorization',
      'Accept',
      'X-Request-Id',
      'Range',
      'X-Requested-With',
      'X-CSRF-Token',
    ],
    exposedHeaders: ['Content-Range', 'Accept-Ranges', 'Content-Length', 'X-CSRF-Token'],
    optionsSuccessStatus: 200, // For legacy browser support
  });

  // API prefix
  const apiPrefix = configService.get('API_PREFIX', 'api/v1');
  app.setGlobalPrefix(apiPrefix, {
    exclude: ['/', 'health', 'api/docs', 'api/docs-json', 'api/docs-yaml'],
  });

  // Swagger documentation (disabled in production unless SWAGGER_ENABLED=true).
  // /api/docs always responds so frontend links do not 404 when the UI is off.
  const swaggerEnabled = configService.get<boolean>('swagger.enabled');
  if (swaggerEnabled) {
    const config = new DocumentBuilder()
      .setTitle('Pitchside API')
      .setDescription('Pitchside API gateway')
      .setVersion('1.0')
      .addBearerAuth()
      .addTag('Analysis', 'Video analysis endpoints')
      .addTag('DNA', 'Tactical DNA analysis endpoints')
      .addTag('Simulation', 'Tactical simulation endpoints')
      .addTag('Auth', 'Authentication endpoints')
      .addTag('Users', 'User profile, favorites, and activity')
      .addTag('Export', 'Data export endpoints')
      .addTag('Notifications', 'Notifications and digest endpoints')
      .addTag('Recruitment', 'Recruitment and shortlist endpoints')
      .addTag('WebSocket', 'Real-time communication')
      .build();

    const document = SwaggerModule.createDocument(app, config);
    SwaggerModule.setup('api/docs', app, document, {
      useGlobalPrefix: false,
      customSiteTitle: 'Pitchside API',
      swaggerOptions: {
        persistAuthorization: true,
      },
    });
  } else {
    const http = app.getHttpAdapter();
    http.get('/api/docs', (_req: any, res: any) => {
      res.status(200).type('html').send(
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Pitchside API</title></head>' +
        '<body style="font-family:sans-serif;max-width:40rem;margin:3rem auto;line-height:1.5">' +
        '<h1>Pitchside API</h1>' +
        '<p>Interactive Swagger is turned off on this server. Set SWAGGER_ENABLED=true to open the full UI at this address.</p>' +
        '</body></html>',
      );
    });
    http.get('/api/docs-json', (_req: any, res: any) => {
      res.status(200).json({
        openapi: '3.0.0',
        info: {
          title: 'Pitchside API',
          version: '1.0.0',
          description: 'Swagger UI is disabled. Set SWAGGER_ENABLED=true to expose the full spec.',
        },
        paths: {},
      });
    });
    logger.log('Swagger UI disabled — /api/docs returns a placeholder (set SWAGGER_ENABLED=true for the full UI)');
  }

  return app;
}

async function bootstrap() {
  const app = await createApp();
  const configService = app.get(ConfigService);
  const logger = new Logger('Bootstrap');
  const swaggerEnabled = configService.get<boolean>('swagger.enabled');

  const portRaw = configService.get<string>('PORT') ?? configService.get<number>('port');
  const port = (typeof portRaw === 'number' && !Number.isNaN(portRaw))
    ? portRaw
    : parseInt(String(portRaw || 3001), 10) || 3001;
  await app.listen(port);

  logger.log(`Pitchside API running on: http://localhost:${port}`);
  if (swaggerEnabled) {
    logger.log(`API Documentation available at: http://localhost:${port}/api/docs`);
  }
  logger.log(`Python API URL: ${configService.get('PYTHON_API_URL')}`);
}

if (require.main === module) {
  bootstrap();
}
