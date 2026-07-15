import { CACHE_MANAGER } from '@nestjs/cache-manager';
import { Test, TestingModule } from '@nestjs/testing';
import { PrismaService } from '../../src/common/prisma/prisma.service';
import { ConfigService } from '@nestjs/config';

export class TestUtils {
  static async createTestingModule(providers: any[], imports: any[] = []) {
    const module: TestingModule = await Test.createTestingModule({
      imports,
      providers: [
        ...providers,
        {
          provide: PrismaService,
          useValue: {
            user: {
              findUnique: jest.fn(),
              findFirst: jest.fn(),
              findMany: jest.fn(),
              create: jest.fn(),
              update: jest.fn(),
              delete: jest.fn(),
            },
            team: {
              findUnique: jest.fn(),
              findFirst: jest.fn(),
              findMany: jest.fn(),
              create: jest.fn(),
              update: jest.fn(),
              delete: jest.fn(),
            },
            player: {
              findUnique: jest.fn(),
              findFirst: jest.fn(),
              findMany: jest.fn(),
              create: jest.fn(),
              update: jest.fn(),
              delete: jest.fn(),
            },
            analysis: {
              findUnique: jest.fn(),
              findFirst: jest.fn(),
              findMany: jest.fn(),
              create: jest.fn(),
              update: jest.fn(),
              delete: jest.fn(),
            },
            $transaction: jest.fn(),
            $queryRaw: jest.fn(),
          },
        },
        {
          provide: ConfigService,
          useValue: {
            get: jest.fn((key: string, defaultValue?: any) => {
              const config: Record<string, any> = {
                'pythonApi.url': 'http://localhost:8000',
                'pythonApi.timeout': 30000,
                'upload.uploadDir': './uploads',
                'apiFootball.baseUrl': 'https://v3.football.api-sports.io',
                'apiFootball.apiKey': 'test-key',
                'apiFootball.timeout': 10000,
                'jwt.secret': 'test-secret',
                'jwt.expiresIn': '24h',
                PORT: 3000,
                API_PREFIX: 'api/v1',
              };
              return config[key] || defaultValue;
            }),
          },
        },
        {
          provide: CACHE_MANAGER,
          useValue: {
            get: jest.fn().mockResolvedValue(undefined),
            set: jest.fn().mockResolvedValue(undefined),
            del: jest.fn().mockResolvedValue(undefined),
          },
        },
      ],
    }).compile();

    return module;
  }

  static createMockUser(overrides: any = {}) {
    return {
      id: 'user-id-1',
      email: 'test@example.com',
      username: 'testuser',
      firstName: 'Test',
      lastName: 'User',
      role: 'user',
      passwordHash: '$2a$12$LQv3c1yqBWVHxkd0LpX8UuF4vK5h5h5h5h5h5h5h5h5h5h5h5h5h5', // dummy hash for 'password123'
      isActive: true,
      emailVerified: false,
      createdAt: new Date(),
      updatedAt: new Date(),
      ...overrides,
    };
  }

  static createMockTeam(overrides: any = {}) {
    return {
      id: 'team-id-1',
      name: 'Test Team',
      league: 'Premier League',
      country: 'England',
      createdBy: 'user-id-1',
      isActive: true,
      createdAt: new Date(),
      updatedAt: new Date(),
      ...overrides,
    };
  }

  static createMockPlayer(overrides: any = {}) {
    return {
      id: 'player-id-1',
      teamId: 'team-id-1',
      name: 'Test Player',
      position: 'MID',
      jerseyNumber: 10,
      isActive: true,
      createdAt: new Date(),
      updatedAt: new Date(),
      ...overrides,
    };
  }

  static createMockAnalysis(overrides: any = {}) {
    return {
      id: 'analysis-id-1',
      userId: 'user-id-1',
      title: 'Test Analysis',
      status: 'completed',
      progress: 100,
      isPublic: false,
      createdAt: new Date(),
      updatedAt: new Date(),
      ...overrides,
    };
  }
}

