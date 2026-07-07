import { Injectable } from '@nestjs/common';
import { PythonClientService } from '../../shared/integrations/python-client/python-client.service';

@Injectable()
export class MlProxyService {
  constructor(private readonly python: PythonClientService) {}

  get(path: string, params?: Record<string, string>) {
    return this.python.get(path, params);
  }

  post(path: string, body?: unknown) {
    return this.python.post(path, body);
  }

  getSafe<T>(path: string, fallback: T, params?: Record<string, string>) {
    return this.python.getSafe<T>(path, fallback, params);
  }

  postMultipart(path: string, file: Express.Multer.File, fields?: Record<string, string>) {
    return this.python.postMultipart(path, file, fields);
  }

  proxyStream(path: string, res: import('express').Response) {
    return this.python.proxyStream(path, res);
  }

  proxyPostStream(path: string, body: unknown, res: import('express').Response) {
    return this.python.proxyPostStream(path, body, res);
  }
}
