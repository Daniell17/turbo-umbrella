import { INestApplication } from '@nestjs/common';
import request from 'supertest';
import { createE2eApp } from '../utils/e2e-app';

describe('Gateway smoke (e2e)', () => {
  let app: INestApplication;

  beforeAll(async () => {
    app = await createE2eApp();
  });

  afterAll(async () => {
    await app.close();
  });

  it('GET /health should return health status', () => {
    return request(app.getHttpServer())
      .get('/health')
      .expect(200)
      .expect((res) => {
        expect(res.body).toHaveProperty('data');
        expect(res.body.data).toHaveProperty('status');
        expect(res.body).toHaveProperty('timestamp');
      });
  });

  it('GET /api/v1/search?q=test should return unified search payload', () => {
    return request(app.getHttpServer())
      .get('/api/v1/search')
      .query({ q: 'test' })
      .expect(200)
      .expect((res) => {
        expect(res.body).toBeDefined();
      });
  });
});
