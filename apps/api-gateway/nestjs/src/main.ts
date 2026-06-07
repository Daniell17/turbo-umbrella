import { NestFactory } from '@nestjs/core';
import { Logger, ValidationPipe } from '@nestjs/common';
import { SwaggerModule, DocumentBuilder } from '@nestjs/swagger';
import { ConfigService } from '@nestjs/config';
import helmet from 'helmet';
import { AppModule } from './app.module';
import { LoggingInterceptor } from './common/interceptors/logging.interceptor';
import { TransformInterceptor } from './common/interceptors/transform.interceptor';
import { HttpExceptionFilter } from './common/filters/http-exception.filter';

async function bootstrap() {
  const app = await NestFactory.create(AppModule, { rawBody: true });
  const configService = app.get(ConfigService);

  app.use(helmet({
    contentSecurityPolicy: {
      directives: {
        defaultSrc: ["'self'"],
        styleSrc: ["'self'", "'unsafe-inline'"],
        scriptSrc: ["'self'"],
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
  const corsOrigins = configService.get('CORS_ORIGINS')?.split(',') || [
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

      // In development, allow localhost
      const nodeEnv = configService.get('NODE_ENV') || 'development';
      if (nodeEnv === 'development' && origin && origin.startsWith('http://localhost:')) {
        return callback(null, true);
      }

      return callback(new Error('Not allowed by CORS'), false);
    },
    credentials: true,
    methods: ['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'OPTIONS'],
    allowedHeaders: ['Content-Type', 'Authorization', 'Accept'],
    optionsSuccessStatus: 200, // For legacy browser support
  });

  // API prefix
  const apiPrefix = configService.get('API_PREFIX', 'api/v1');
  app.setGlobalPrefix(apiPrefix, {
    exclude: ['/', 'health', 'simulator', 'dna', 'archive', 'export'],
  });

  // Swagger documentation
  const config = new DocumentBuilder()
    .setTitle('Football Tactical Analysis Gateway')
    .setDescription('NestJS API Gateway for Football Tactical Analysis System')
    .setVersion('1.0')
    .addBearerAuth()
    .addTag('Analysis', 'Video analysis endpoints')
    .addTag('DNA', 'Tactical DNA analysis endpoints')
    .addTag('Simulation', 'Tactical simulation endpoints')
    .addTag('Auth', 'Authentication endpoints')
    .addTag('WebSocket', 'Real-time communication')
    .build();

  const document = SwaggerModule.createDocument(app, config);
  SwaggerModule.setup('api/docs', app, document, {
    swaggerOptions: {
      persistAuthorization: true,
    },
  });

  const portRaw = configService.get<string>('PORT') ?? configService.get<number>('port');
  const port = (typeof portRaw === 'number' && !Number.isNaN(portRaw))
    ? portRaw
    : parseInt(String(portRaw || 3000), 10) || 3000;
  await app.listen(port);

  const logger = new Logger('Bootstrap');
  logger.log(`Football Tactical Analysis Gateway running on: http://localhost:${port}`);
  logger.log(`API Documentation available at: http://localhost:${port}/api/docs`);
  logger.log(`Python API URL: ${configService.get('PYTHON_API_URL')}`);
}

bootstrap();
