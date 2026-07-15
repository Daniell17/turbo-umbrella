export const configuration = () => ({
  port: parseInt(process.env.PORT, 10) || 3001,
  nodeEnv: process.env.NODE_ENV || 'development',
  apiPrefix: process.env.API_PREFIX || 'api/v1',

  swagger: {
    enabled:
      process.env.SWAGGER_ENABLED === 'true' ||
      (process.env.NODE_ENV !== 'production' && process.env.SWAGGER_ENABLED !== 'false'),
  },

  // Python API configuration (ML_CORE_URL is an alias for PYTHON_API_URL)
  pythonApi: {
    url:
      process.env.ML_CORE_URL ||
      process.env.PYTHON_API_URL ||
      'http://localhost:8000',
    timeout: parseInt(process.env.PYTHON_API_TIMEOUT, 10) || 300000,
    analysisTimeout: parseInt(process.env.PYTHON_ANALYSIS_TIMEOUT, 10) || 600000,
    serviceToken: process.env.ML_SERVICE_TOKEN || process.env.PYTHON_SERVICE_TOKEN || '',
  },

  // File upload configuration
  upload: {
    maxFileSize: process.env.MAX_FILE_SIZE || '100MB',
    uploadDir: process.env.UPLOAD_DIR || './uploads',
    allowedMimeTypes: (
      process.env.UPLOAD_ALLOWED_MIME_TYPES ||
      'video/mp4,video/webm,video/quicktime,video/x-msvideo,video/x-matroska'
    ).split(','),
  },

  email: {
    resendApiKey: process.env.RESEND_API_KEY || '',
    smtpUrl: process.env.SMTP_URL || '',
    from: process.env.EMAIL_FROM || 'Football Analysis <onboarding@resend.dev>',
  },

  // Prod honesty / feature flags
  allowMockAnalysis: process.env.ALLOW_MOCK_ANALYSIS === 'true',
  mlServiceToken: process.env.ML_SERVICE_TOKEN || process.env.PYTHON_SERVICE_TOKEN || '',

  // Database configuration
  database: {
    host: process.env.DATABASE_HOST,
    port: parseInt(process.env.DATABASE_PORT, 10) || 5432,
    username: process.env.DATABASE_USER,
    password: process.env.DATABASE_PASSWORD,
    name: process.env.DATABASE_NAME,
    url: process.env.DATABASE_URL,
  },

  // Redis configuration (local TCP or Upstash rediss:// URL)
  redis: {
    url: process.env.REDIS_URL,
    host: process.env.REDIS_HOST || 'localhost',
    port: parseInt(process.env.REDIS_PORT, 10) || 6379,
    password: process.env.REDIS_PASSWORD || undefined,
    db: parseInt(process.env.REDIS_DB, 10) || 0,
  },

  // Upstash Redis REST (optional — used when REDIS_URL is not set)
  upstashRedis: {
    restUrl: process.env.UPSTASH_REDIS_REST_URL,
    restToken: process.env.UPSTASH_REDIS_REST_TOKEN,
  },

  // JWT configuration
  jwt: {
    secret: process.env.JWT_SECRET,
    expiresIn: process.env.JWT_EXPIRES_IN || '24h',
  },

  // CORS configuration
  cors: {
    origins: process.env.CORS_ORIGINS?.split(',') || [
      'http://localhost:3000',
      'http://localhost:3001',
      'http://localhost:3002',
      'https://football-analysis-frontend.vercel.app',
    ],
  },

  // Rate limiting (RATE_LIMIT_* preferred; THROTTLE_* kept for backward compatibility)
  throttle: {
    ttl: parseInt(process.env.THROTTLE_TTL, 10) || 60,
    limit: parseInt(process.env.THROTTLE_LIMIT, 10) || 100,
  },

  rateLimit: {
    ttlMs:
      parseInt(process.env.RATE_LIMIT_TTL_MS, 10) ||
      (parseInt(process.env.THROTTLE_TTL, 10) || 60) * 1000,
    max:
      parseInt(process.env.RATE_LIMIT_MAX, 10) ||
      parseInt(process.env.THROTTLE_LIMIT, 10) ||
      100,
    apiKeyMax: parseInt(process.env.RATE_LIMIT_API_KEY_MAX, 10) || 1000,
    apiKeyWindowMs:
      parseInt(process.env.RATE_LIMIT_API_KEY_WINDOW_MS, 10) || 60000,
  },

  // WebSocket configuration
  websocket: {
    port: parseInt(process.env.WEBSOCKET_PORT, 10) || 3001,
  },

  // Logging
  logging: {
    level: process.env.LOG_LEVEL || 'debug',
  },

  // Football-Data.org v4 (https://www.football-data.org/documentation/quickstart)
  footballData: {
    baseUrl: process.env.FOOTBALL_DATA_BASE_URL || 'https://api.football-data.org/v4',
    apiKey: process.env.FOOTBALL_DATA_API_KEY,
    timeout: parseInt(process.env.FOOTBALL_DATA_TIMEOUT, 10) || 10000,
    competitions: process.env.FOOTBALL_DATA_COMPETITIONS || 'PL,PD,BL1,SA,FL1',
  },

  // Understat xG scraper (Puppeteer) — https://understat.com
  understat: {
    enabled: process.env.UNDERSTAT_ENABLED !== 'false',
    headless: process.env.UNDERSTAT_HEADLESS !== 'false',
    timeoutMs: parseInt(process.env.UNDERSTAT_TIMEOUT_MS, 10) || 45000,
    season: process.env.UNDERSTAT_SEASON
      ? parseInt(process.env.UNDERSTAT_SEASON, 10)
      : undefined,
    cacheTtlSeconds: parseInt(process.env.UNDERSTAT_CACHE_TTL_SECONDS, 10) || 21600,
  },

  // FBref HTML scraper — https://fbref.com
  fbref: {
    enabled: process.env.FBREF_ENABLED !== 'false',
    timeoutMs: parseInt(process.env.FBREF_TIMEOUT_MS, 10) || 45000,
    season: process.env.FBREF_SEASON
      ? parseInt(process.env.FBREF_SEASON, 10)
      : undefined,
    cacheTtlSeconds: parseInt(process.env.FBREF_CACHE_TTL_SECONDS, 10) || 43200,
    cookies: process.env.FBREF_COOKIES || '',
  },

  // Multi-source daily ingestion orchestrator
  ingestion: {
    enabled: process.env.INGESTION_ENABLED !== 'false',
    defaultCron: process.env.INGESTION_QSTASH_CRON || '0 4 * * *',
    sourceStaggerSeconds:
      parseInt(process.env.INGESTION_SOURCE_STAGGER_SECONDS, 10) || 300,
  },

  sofascore: {
    enabled: process.env.SOFASCORE_ENABLED !== 'false',
  },

  transfermarkt: {
    enabled: process.env.TRANSFERMARKT_ENABLED !== 'false',
  },

  // Upstash QStash — async scraper jobs
  qstash: {
    enabled: process.env.QSTASH_ENABLED !== 'false',
    url: process.env.QSTASH_URL || 'https://qstash.upstash.io',
    token: process.env.QSTASH_TOKEN,
    callbackBaseUrl: process.env.QSTASH_CALLBACK_BASE_URL || process.env.PUBLIC_API_URL,
    currentSigningKey: process.env.QSTASH_CURRENT_SIGNING_KEY,
    nextSigningKey: process.env.QSTASH_NEXT_SIGNING_KEY,
    verifySignature: process.env.QSTASH_VERIFY_SIGNATURE !== 'false',
    defaultRetries: parseInt(process.env.QSTASH_RETRIES, 10) || 3,
    leagueStaggerSeconds:
      parseInt(process.env.UNDERSTAT_QSTASH_LEAGUE_STAGGER_SECONDS, 10) || 120,
    defaultCron: process.env.UNDERSTAT_QSTASH_CRON,
    scheduleOnBoot: process.env.QSTASH_SCHEDULE_ON_BOOT !== 'false',
  },
});
