import {
  BadGatewayException,
  BadRequestException,
  HttpException,
  HttpStatus,
  NotFoundException,
  ServiceUnavailableException,
} from '@nestjs/common';
import { AxiosError } from 'axios';

function upstreamDetail(error: AxiosError<{ message?: unknown; detail?: unknown }>): string | undefined {
  const data = error.response?.data;
  if (!data || typeof data !== 'object') return undefined;
  const message = data.message ?? data.detail;
  if (typeof message === 'string' && message.trim()) return message.trim();
  if (Array.isArray(message) && message.every((part) => typeof part === 'string')) return message.join('; ');
  return undefined;
}

/**
 * Turn a Python-engine failure into an HTTP error with a message the client can show.
 * Upstream 401/403 stay off the user-auth status so a bad service token does not log the caller out.
 */
export function throwMappedPythonError(error: unknown, service = 'Simulator'): never {
  if (error instanceof HttpException) throw error;

  const axiosError = error instanceof AxiosError ? error : null;
  const status = axiosError?.response?.status;
  const detail = axiosError ? upstreamDetail(axiosError) : undefined;
  const fallback = error instanceof Error ? error.message : undefined;

  if (status === HttpStatus.BAD_REQUEST) {
    throw new BadRequestException(detail || `${service} rejected the request`);
  }
  if (status === HttpStatus.NOT_FOUND) {
    throw new NotFoundException(detail || `${service} resource was not found`);
  }
  if (status === HttpStatus.UNAUTHORIZED || status === HttpStatus.FORBIDDEN) {
    throw new BadGatewayException(
      detail || `${service} engine rejected its service credentials`,
    );
  }
  if (status === HttpStatus.TOO_MANY_REQUESTS) {
    throw new HttpException(
      { statusCode: 429, message: `${service} is rate limited. Try again shortly.`, retryAfter: 30 },
      HttpStatus.TOO_MANY_REQUESTS,
    );
  }
  const reason = detail || fallback;
  throw new ServiceUnavailableException(
    reason ? `${service} engine is unavailable: ${reason}` : `${service} engine is unavailable`,
  );
}
