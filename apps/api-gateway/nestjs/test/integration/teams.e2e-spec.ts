import { INestApplication } from '@nestjs/common';
import request from 'supertest';
import { createE2eApp } from '../utils/e2e-app';

describe('TeamsController (e2e)', () => {
  let app: INestApplication;

  beforeAll(async () => {
    app = await createE2eApp();
  });

  afterAll(async () => {
    await app.close();
  });

  it('/teams (GET) should return teams list', () => {
    return request(app.getHttpServer())
      .get('/api/v1/teams')
      .expect(200)
      .expect((res) => {
        expect(res.body).toHaveProperty('data');
        expect(res.body.data).toHaveProperty('teams');
        expect(Array.isArray(res.body.data.teams)).toBe(true);
      });
  });

  it('/teams/:id (GET) should return 404 for non-existent team', () => {
    return request(app.getHttpServer())
      .get('/api/v1/teams/00000000-0000-4000-8000-000000000000')
      .expect(404);
  });
});
