/**
 * Optional Sentry wrapper — no-ops when @sentry/node is not installed
 * or SENTRY_DSN is unset. Safe to import in production builds.
 */
let initialized = false;

async function loadSentry(): Promise<{
  init: (opts: Record<string, unknown>) => void;
  captureException: (error: unknown, hint?: Record<string, unknown>) => void;
} | null> {
  try {
    // Avoid static resolution so TypeScript/build succeed without the package
    const importer = new Function('specifier', 'return import(specifier)') as (
      specifier: string,
    ) => Promise<any>;
    return await importer('@sentry/node');
  } catch {
    return null;
  }
}

export async function initSentry(): Promise<void> {
  const dsn = process.env.SENTRY_DSN;
  if (!dsn || initialized) {
    if (!dsn) return;
  }

  const Sentry = await loadSentry();
  if (!Sentry) {
    console.warn(
      '[observability] SENTRY_DSN is set but @sentry/node is not installed; skipping Sentry init',
    );
    initialized = true;
    return;
  }

  Sentry.init({
    dsn,
    environment: process.env.NODE_ENV || 'development',
    tracesSampleRate: Number(process.env.SENTRY_TRACES_SAMPLE_RATE || 0.1),
  });
  initialized = true;
}

export function captureException(error: unknown, context?: Record<string, unknown>): void {
  if (!process.env.SENTRY_DSN) return;
  void loadSentry().then((Sentry) => {
    Sentry?.captureException(error, context ? { extra: context } : undefined);
  });
}
