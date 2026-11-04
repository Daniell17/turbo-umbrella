import { HttpException, HttpStatus } from '@nestjs/common';

/** Minimal view of an axios-style error; avoids `any` while staying library-agnostic. */
export interface UpstreamErrorLike {
  message?: string;
  code?: string;
  name?: string;
  response?: { status?: number; headers?: Record<string, unknown>; data?: unknown };
}

function asUpstreamError(err: unknown): UpstreamErrorLike {
  return typeof err === 'object' && err !== null ? (err as UpstreamErrorLike) : { message: String(err) };
}

const TIMEOUT_CODES = new Set(['ECONNABORTED', 'ETIMEDOUT', 'ESOCKETTIMEDOUT']);
const NETWORK_CODES = new Set(['ECONNRESET', 'ECONNREFUSED', 'ENOTFOUND', 'EAI_AGAIN', 'EPIPE', 'ERR_NETWORK']);

export function isTimeout(err: unknown): boolean {
  const e = asUpstreamError(err);
  return TIMEOUT_CODES.has(e.code ?? '') || e.name === 'TimeoutError' || e.name === 'AbortError' || /timeout/i.test(e.message ?? '');
}

/** Retry only transient failures: timeouts, connection errors and upstream 5xx. Never 4xx (incl. 429). */
export function isRetryable(err: unknown): boolean {
  const e = asUpstreamError(err);
  const status = e.response?.status;
  if (status != null) return status >= 500;
  return isTimeout(err) || NETWORK_CODES.has(e.code ?? '');
}

export interface RetryOptions {
  retries?: number;
  baseDelayMs?: number;
  sleep?: (ms: number) => Promise<void>;
  onRetry?: (attempt: number, err: unknown) => void;
}

const defaultSleep = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));

/** Exponential backoff with full jitter: attempt n waits rand(0, base * 2^n). */
export async function withRetry<T>(fn: () => Promise<T>, opts: RetryOptions = {}): Promise<T> {
  const { retries = 2, baseDelayMs = 300, sleep = defaultSleep, onRetry } = opts;
  let attempt = 0;
  for (;;) {
    try {
      return await fn();
    } catch (err) {
      if (attempt >= retries || !isRetryable(err)) throw err;
      onRetry?.(attempt + 1, err);
      await sleep(Math.round(Math.random() * baseDelayMs * 2 ** attempt));
      attempt += 1;
    }
  }
}

function upstreamMessage(e: UpstreamErrorLike): string | undefined {
  const data = e.response?.data;
  if (data && typeof data === 'object' && 'message' in data && typeof (data as { message: unknown }).message === 'string') {
    return (data as { message: string }).message;
  }
  return undefined;
}

/**
 * Translate an upstream failure into the HTTP status *our* client should see:
 * - 404 stays 404 (unknown match/team), 429 stays 429 with retryAfter
 * - 400/401/403 are our request/key/plan problems, not the caller's -> 502
 * - timeouts -> 504, everything else (5xx, network) -> 502
 */
export function toGatewayException(err: unknown, provider = 'Football-Data.org'): HttpException {
  if (err instanceof HttpException) return err;
  const e = asUpstreamError(err);
  const status = e.response?.status;
  if (status === HttpStatus.TOO_MANY_REQUESTS) {
    const header = e.response?.headers?.['retry-after'];
    const retryAfter = parseInt(String(header ?? ''), 10) || 60;
    return new HttpException({ statusCode: 429, message: `${provider} rate limit reached. Try again shortly.`, retryAfter }, HttpStatus.TOO_MANY_REQUESTS);
  }
  if (status === HttpStatus.NOT_FOUND) {
    return new HttpException({ statusCode: 404, message: upstreamMessage(e) ?? 'Not found upstream' }, HttpStatus.NOT_FOUND);
  }
  if (isTimeout(err)) {
    return new HttpException({ statusCode: 504, message: `${provider} did not respond in time` }, HttpStatus.GATEWAY_TIMEOUT);
  }
  const detail = status ? `${provider} returned ${status}` : `${provider} is unreachable`;
  return new HttpException({ statusCode: 502, message: detail, upstreamStatus: status ?? null }, HttpStatus.BAD_GATEWAY);
}
