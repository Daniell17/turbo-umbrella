import { Test, TestingModule } from '@nestjs/testing';
import { INestApplication } from '@nestjs/common';
import * as request from 'supertest';
import { AppModule } from '../../src/app.module';

describe('TeamsController (e2e)', () => {
  let app: INestApplication;

  beforeAll(async () => {
    const moduleFixture: TestingModule = await Test.createTestingModule({
      imports: [AppModule],
    }).compile();

    app = moduleFixture.createNestApplication();
    await app.init();
  });

  afterAll(async () => {
    await app.close();
  });

  it('/teams (GET) should return teams list', () => {
    return request(app.getHttpServer())
      .get('/api/v1/teams')
      .expect(200)
      .expect((res) => {
        expect(res.body).toHaveProperty('teams');
        expect(Array.isArray(res.body.teams)).toBe(true);
      });
  });

  it('/teams/:id (GET) should return 404 for non-existent team', () => {
    return request(app.getHttpServer())
      .get('/api/v1/teams/non-existent-id')
      .expect(404);
  });
});

