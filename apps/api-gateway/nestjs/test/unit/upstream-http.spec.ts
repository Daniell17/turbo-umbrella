import { HttpException } from '@nestjs/common';
import { isRetryable, isTimeout, toGatewayException, withRetry } from '../../src/modules/football/upstream-http';

const httpErr = (status: number, headers: Record<string, string> = {}, data?: unknown) => ({ message: `HTTP ${status}`, response: { status, headers, data } });

describe('upstream-http', () => {
  it('classifies retryable failures', () => {
    expect(isRetryable(httpErr(503))).toBe(true);
    expect(isRetryable({ code: 'ECONNRESET' })).toBe(true);
    expect(isRetryable({ code: 'ECONNABORTED', message: 'timeout of 10000ms exceeded' })).toBe(true);
    expect(isRetryable(httpErr(429))).toBe(false);
    expect(isRetryable(httpErr(404))).toBe(false);
    expect(isTimeout({ name: 'TimeoutError' })).toBe(true);
  });

  it('maps upstream errors to gateway status codes', () => {
    const status = (e: unknown) => toGatewayException(e).getStatus();
    expect(status(httpErr(404, {}, { message: 'Match not found' }))).toBe(404);
    expect(status(httpErr(403))).toBe(502);
    expect(status(httpErr(500))).toBe(502);
    expect(status({ code: 'ENOTFOUND' })).toBe(502);
    expect(status({ code: 'ECONNABORTED', message: 'timeout' })).toBe(504);
    const rl = toGatewayException(httpErr(429, { 'retry-after': '17' }));
    expect(rl.getStatus()).toBe(429);
    expect(rl.getResponse()).toMatchObject({ retryAfter: 17 });
    expect((toGatewayException(httpErr(404, {}, { message: 'Match not found' })).getResponse() as { message: string }).message).toBe('Match not found');
  });

  it('passes existing HttpExceptions through untouched', () => {
    const e = new HttpException('nope', 418);
    expect(toGatewayException(e)).toBe(e);
  });

  describe('withRetry', () => {
    const sleep = jest.fn(() => Promise.resolve());
    beforeEach(() => sleep.mockClear());

    it('retries transient errors then succeeds', async () => {
      const fn = jest.fn().mockRejectedValueOnce(httpErr(502)).mockRejectedValueOnce({ code: 'ECONNRESET' }).mockResolvedValue('ok');
      await expect(withRetry(fn, { retries: 2, sleep })).resolves.toBe('ok');
      expect(fn).toHaveBeenCalledTimes(3);
      expect(sleep).toHaveBeenCalledTimes(2);
    });

    it('gives up after the retry budget', async () => {
      const fn = jest.fn().mockRejectedValue(httpErr(503));
      await expect(withRetry(fn, { retries: 1, sleep })).rejects.toMatchObject({ response: { status: 503 } });
      expect(fn).toHaveBeenCalledTimes(2);
    });

    it('never retries client errors', async () => {
      const fn = jest.fn().mockRejectedValue(httpErr(429));
      await expect(withRetry(fn, { retries: 3, sleep })).rejects.toBeDefined();
      expect(fn).toHaveBeenCalledTimes(1);
      expect(sleep).not.toHaveBeenCalled();
    });
  });
});
