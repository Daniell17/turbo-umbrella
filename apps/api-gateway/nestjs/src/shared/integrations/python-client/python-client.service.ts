import { Injectable, Logger } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { HttpService } from '@nestjs/axios';
import { AxiosError } from 'axios';
import { firstValueFrom } from 'rxjs';
import FormData from 'form-data';
import { Readable } from 'stream';

export type MlHealthResult = {
  status: string;
  latencyMs: number;
  reachable: boolean;
  version?: string;
  degraded_mode?: boolean;
  modules_available?: Record<string, boolean>;
  analysis_modules_available?: boolean;
};

@Injectable()
export class PythonClientService {
  private readonly logger = new Logger(PythonClientService.name);
  private readonly baseUrl: string;
  private readonly timeout: number;
  private readonly analysisTimeout: number;
  private readonly serviceToken: string;
  private lastHealthLatencyMs: number | null = null;

  constructor(
    private readonly httpService: HttpService,
    private readonly configService: ConfigService,
  ) {
    this.baseUrl = (this.configService.get<string>('pythonApi.url') ?? 'http://localhost:8000').replace(
      /\/$/,
      '',
    );
    this.timeout = this.configService.get<number>('pythonApi.timeout') ?? 300000;
    this.analysisTimeout = this.configService.get<number>('pythonApi.analysisTimeout') ?? 600000;
    this.serviceToken = this.configService.get<string>('pythonApi.serviceToken') ?? '';
  }

  private authHeaders(extra?: Record<string, string>): Record<string, string> {
    const headers: Record<string, string> = { ...(extra ?? {}) };
    if (this.serviceToken) {
      headers['X-ML-Service-Token'] = this.serviceToken;
      headers.Authorization = `Bearer ${this.serviceToken}`;
    }
    return headers;
  }

  getBaseUrl(): string {
    return this.baseUrl;
  }

  getTimeout(): number {
    return this.timeout;
  }

  getAnalysisTimeout(): number {
    return this.analysisTimeout;
  }

  getLastHealthLatencyMs(): number | null {
    return this.lastHealthLatencyMs;
  }

  private url(path: string): string {
    const p = path.startsWith('/') ? path : `/${path}`;
    return `${this.baseUrl}${p}`;
  }

  private shouldRetry(error: unknown): boolean {
    if (!(error instanceof AxiosError)) {
      return true;
    }
    const status = error.response?.status;
    if (status != null && status >= 400 && status < 500 && status !== 408 && status !== 429) {
      return false;
    }
    return true;
  }

  private async withRetry<T>(label: string, fn: () => Promise<T>): Promise<T> {
    try {
      return await fn();
    } catch (error) {
      if (!this.shouldRetry(error)) {
        throw error;
      }
      this.logger.warn(`Python ${label} failed, retrying once: ${error instanceof Error ? error.message : String(error)}`);
      return fn();
    }
  }

  async get<T = unknown>(path: string, params?: Record<string, string>): Promise<T> {
    return this.withRetry(`GET ${path}`, async () => {
      const response = await firstValueFrom(
        this.httpService.get<T>(this.url(path), {
          params,
          timeout: this.timeout,
          headers: this.authHeaders(),
        }),
      );
      return response.data;
    });
  }

  async post<T = unknown>(path: string, body?: unknown): Promise<T> {
    return this.withRetry(`POST ${path}`, async () => {
      const response = await firstValueFrom(
        this.httpService.post<T>(this.url(path), body ?? {}, {
          timeout: this.timeout,
          headers: this.authHeaders(),
        }),
      );
      return response.data;
    });
  }

  async put<T = unknown>(path: string, body?: unknown): Promise<T> {
    return this.withRetry(`PUT ${path}`, async () => {
      const response = await firstValueFrom(
        this.httpService.put<T>(this.url(path), body ?? {}, {
          timeout: this.timeout,
          headers: this.authHeaders(),
        }),
      );
      return response.data;
    });
  }

  async delete<T = unknown>(path: string): Promise<T> {
    return this.withRetry(`DELETE ${path}`, async () => {
      const response = await firstValueFrom(
        this.httpService.delete<T>(this.url(path), {
          timeout: this.timeout,
          headers: this.authHeaders(),
        }),
      );
      return response.data;
    });
  }

  async postMultipart(
    path: string,
    file: Express.Multer.File,
    fields?: Record<string, string>,
  ): Promise<unknown> {
    const formData = new FormData();
    formData.append('video', file.buffer, {
      filename: file.originalname,
      contentType: file.mimetype,
    });
    if (fields) {
      for (const [key, value] of Object.entries(fields)) {
        formData.append(key, value);
      }
    }
    return this.postFormData(path, formData);
  }

  async postFormData(
    path: string,
    formData: FormData,
    options?: { timeout?: number },
  ): Promise<unknown> {
    const timeout = options?.timeout ?? this.timeout;
    return this.withRetry(`POST ${path}`, async () => {
      const response = await firstValueFrom(
        this.httpService.post(this.url(path), formData, {
          headers: this.authHeaders(formData.getHeaders() as Record<string, string>),
          timeout,
          maxBodyLength: Infinity,
          maxContentLength: Infinity,
        }),
      );
      return response.data;
    });
  }

  async proxyStream(path: string, res: import('express').Response): Promise<void> {
    const response = await firstValueFrom(
      this.httpService.get(this.url(path), {
        responseType: 'stream',
        timeout: this.timeout,
        headers: this.authHeaders(),
      }),
    );
    res.set(response.headers as Record<string, string>);
    (response.data as Readable).pipe(res);
  }

  async proxyPostStream(
    path: string,
    body: unknown,
    res: import('express').Response,
  ): Promise<void> {
    const response = await firstValueFrom(
      this.httpService.post(this.url(path), body ?? {}, {
        responseType: 'stream',
        timeout: this.timeout,
        headers: this.authHeaders(),
      }),
    );
    res.set(response.headers as Record<string, string>);
    (response.data as Readable).pipe(res);
  }

  async checkHealth(): Promise<MlHealthResult> {
    const started = Date.now();
    try {
      const data = await firstValueFrom(
        this.httpService.get<{
          status?: string;
          degraded_mode?: boolean;
          modules_available?: Record<string, boolean>;
          analysis_modules_available?: boolean;
          version?: string;
        }>(this.url('/health'), {
          timeout: Math.min(this.timeout, 10000),
          headers: this.authHeaders(),
        }),
      );
      const latencyMs = Date.now() - started;
      this.lastHealthLatencyMs = latencyMs;
      const status = data.data.status ?? 'unknown';
      return {
        status,
        latencyMs,
        reachable: status === 'healthy',
        version: data.data.version,
        degraded_mode: data.data.degraded_mode,
        modules_available: data.data.modules_available,
        analysis_modules_available: data.data.analysis_modules_available,
      };
    } catch (error) {
      const latencyMs = Date.now() - started;
      this.lastHealthLatencyMs = latencyMs;
      const message = error instanceof Error ? error.message : String(error);
      this.logger.warn(`ML health check failed (${latencyMs}ms): ${message}`);
      return {
        status: 'unavailable',
        latencyMs,
        reachable: false,
        degraded_mode: true,
        modules_available: {},
      };
    }
  }

  async getSafe<T = unknown>(
    path: string,
    fallback: T,
    params?: Record<string, string>,
  ): Promise<T> {
    try {
      return await this.get<T>(path, params);
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      this.logger.error(`Python GET ${path} failed: ${message}`);
      return fallback;
    }
  }

  async postSafe<T = unknown>(path: string, body: unknown, fallback: T): Promise<T> {
    try {
      return await this.post<T>(path, body);
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      this.logger.error(`Python POST ${path} failed: ${message}`);
      return fallback;
    }
  }
}
