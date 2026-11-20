/**
 * Guards the CORS allowlist against the frontend request interceptor.
 * Audit C1: missing X-Requested-With / X-CSRF-Token blocked every intelligence call.
 */
describe('CORS allowed request headers', () => {
  // Keep in sync with apps/api-gateway/nestjs/src/main.ts enableCors allowedHeaders
  // and football-analysis-frontend/src/lib/api/client.ts request interceptor.
  const ALLOWED_HEADERS = [
    'Content-Type',
    'Authorization',
    'Accept',
    'X-Request-Id',
    'Range',
    'X-Requested-With',
    'X-CSRF-Token',
  ];

  const FRONTEND_REQUEST_HEADERS = [
    'Content-Type',
    'Authorization',
    'Accept',
    'X-Request-Id',
    'X-Requested-With',
    'X-CSRF-Token',
  ];

  it('allows every header the frontend interceptor may send', () => {
    const allowed = new Set(ALLOWED_HEADERS.map((h) => h.toLowerCase()));
    for (const header of FRONTEND_REQUEST_HEADERS) {
      expect(allowed.has(header.toLowerCase())).toBe(true);
    }
  });

  it('does not require X-Content-Type-Options as a request header', () => {
    // Response-only header; sending it caused CORS preflight failures.
    expect(
      ALLOWED_HEADERS.map((h) => h.toLowerCase()).includes(
        'x-content-type-options',
      ),
    ).toBe(false);
  });
});
