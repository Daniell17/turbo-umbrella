import type { IncomingMessage, ServerResponse } from 'http';
import type { INestApplication } from '@nestjs/common';
import { createApp } from './main';

// Vercel serverless entry: build the Nest app once per warm instance and
// hand every request to its underlying Express handler.
let appPromise: Promise<INestApplication> | null = null;

async function getApp(): Promise<INestApplication> {
  if (!appPromise) {
    appPromise = createApp({ serverless: true })
      .then(async (app) => {
        await app.init();
        return app;
      })
      .catch((err) => {
        appPromise = null;
        throw err;
      });
  }
  return appPromise;
}

export default async function handler(req: IncomingMessage, res: ServerResponse) {
  const app = await getApp();
  const instance = app.getHttpAdapter().getInstance();
  return instance(req, res);
}
