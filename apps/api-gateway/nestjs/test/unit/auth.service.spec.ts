import { Test, TestingModule } from '@nestjs/testing';
import { UnauthorizedException, ConflictException } from '@nestjs/common';
import { JwtService } from '@nestjs/jwt';
import { AuthService } from '../../src/modules/auth/auth.service';
import { PrismaService } from '../../src/common/prisma/prisma.service';
import { TestUtils } from '../utils/test-utils';
import { CACHE_MANAGER } from '@nestjs/cache-manager';
import { EmailService } from '../../src/common/email/email.service';

describe('AuthService', () => {
  let service: AuthService;
  let prismaService: PrismaService;
  let jwtService: JwtService;

  beforeEach(async () => {
    const module: TestingModule = await TestUtils.createTestingModule([
      AuthService,
      {
        provide: JwtService,
        useValue: {
          sign: jest.fn(() => 'mock-token'),
          verify: jest.fn(() => ({ sub: 'user-id-1', type: 'access' })),
        },
      },
      { provide: EmailService, useValue: { send: jest.fn(), sendVerificationEmail: jest.fn(), sendPasswordResetEmail: jest.fn() } },
      { provide: CACHE_MANAGER, useValue: { get: jest.fn(), set: jest.fn(), del: jest.fn() } },
    ]);

    service = module.get<AuthService>(AuthService);
    prismaService = module.get<PrismaService>(PrismaService);
    jwtService = module.get<JwtService>(JwtService);
  });

  it('should be defined', () => {
    expect(service).toBeDefined();
  });

  describe('register', () => {
    it('should throw ConflictException if email already exists', async () => {
      const registerDto = {
        email: 'existing@example.com',
        username: 'newuser',
        password: 'password123',
      };

      (prismaService.user.findFirst as jest.Mock).mockResolvedValue({
        email: 'existing@example.com',
      });

      await expect(service.register(registerDto as any)).rejects.toThrow(
        ConflictException,
      );
    });

    it('should create a new user successfully', async () => {
      const registerDto = {
        email: 'new@example.com',
        username: 'newuser',
        password: 'password123',
      };

      (prismaService.user.findFirst as jest.Mock).mockResolvedValue(null);
      (prismaService.$transaction as jest.Mock).mockImplementation(
        async (callback) => {
          return callback({
            user: {
              create: jest.fn().mockResolvedValue(TestUtils.createMockUser()),
            },
            userPreferences: {
              create: jest.fn().mockResolvedValue({}),
            },
            userSettings: {
              create: jest.fn().mockResolvedValue({}),
            },
          });
        },
      );

      const result = await service.register(registerDto as any);
      expect(result).toHaveProperty('user');
      expect(result).toHaveProperty('accessToken');
    });
  });

  describe('login', () => {
    it('should throw UnauthorizedException for invalid credentials', async () => {
      const loginDto = {
        email: 'test@example.com',
        password: 'wrongpassword',
      };

      (prismaService.user.findUnique as jest.Mock).mockResolvedValue(
        TestUtils.createMockUser(),
      );

      await expect(service.login(loginDto as any)).rejects.toThrow(
        UnauthorizedException,
      );
    });
  });
});

