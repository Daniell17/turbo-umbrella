import { Injectable, UnauthorizedException, ConflictException, BadRequestException, Logger } from '@nestjs/common';
import { JwtService } from '@nestjs/jwt';
import { ConfigService } from '@nestjs/config';
import { PrismaService } from '../../common/prisma/prisma.service';
import * as bcrypt from 'bcryptjs';
import { RegisterDto, LoginDto, UpdateProfileDto, ChangePasswordDto, RequestPasswordResetDto, ResetPasswordDto, VerifyEmailDto, ResendVerificationDto } from './dto/auth.dto';

@Injectable()
export class AuthService {
  private readonly logger = new Logger(AuthService.name);
  private readonly MAX_LOGIN_ATTEMPTS = 5;
  private readonly LOCKOUT_DURATION = 15 * 60 * 1000; // 15 minutes
  private readonly failedLoginAttempts = new Map<string, { count: number; lockedUntil?: Date }>();

  constructor(
    private prisma: PrismaService,
    private jwtService: JwtService,
    private configService: ConfigService,
  ) {}

  async register(registerDto: RegisterDto) {
    const { email, username, password, firstName, lastName, teamAffiliation } = registerDto;

    // Check if user already exists
    const existingUser = await this.prisma.user.findFirst({
      where: {
        OR: [{ email }, { username }],
      },
    });

    if (existingUser) {
      if (existingUser.email === email) {
        throw new ConflictException('Email already registered');
      } else {
        throw new ConflictException('Username already taken');
      }
    }

    // Hash password
    const saltRounds = 12;
    const hashedPassword = await bcrypt.hash(password, saltRounds);

    const user = await this.prisma.$transaction(async (tx) => {
      const newUser = await tx.user.create({
        data: {
          email,
          username,
          passwordHash: hashedPassword,
          firstName,
          lastName,
          teamAffiliation,
        },
      });

      // Create default preferences
      await tx.userPreferences.create({
        data: {
          userId: newUser.id,
          theme: 'dark',
          language: 'en',
          notifications: {
            email: true,
            push: true,
            analysisComplete: true,
            collaborationInvite: true,
            systemUpdates: false,
          },
          accessibilitySettings: {
            highContrast: false,
            largeText: false,
            screenReader: false,
          },
        },
      });

      // Create default settings
      await tx.userSettings.create({
        data: {
          userId: newUser.id,
          privacySettings: {
            profileVisibility: 'private',
            analysisVisibility: 'private',
            showEmail: false,
          },
          dataSharingSettings: {
            shareAnalytics: false,
            shareImprovements: true,
          },
          apiSettings: {
            rateLimit: 1000,
            apiKeyEnabled: false,
          },
        },
      });

      return newUser;
    });

    await this.sendVerificationEmail(user.id, user.email);

    this.logAuditEvent(user.id, 'user_registered', { email: user.email, username: user.username });

    const tokens = await this.generateTokens(user);

    return {
      user: this.sanitizeUser(user),
      ...tokens,
    };
  }

  async login(loginDto: LoginDto, ipAddress?: string, userAgent?: string) {
    const { email, password } = loginDto;

    const user = await this.prisma.user.findUnique({
      where: { email },
    });

    if (!user) {
      this.handleFailedLogin(email);
      this.logAuditEvent(null, 'login_failed', { email, reason: 'user_not_found', ipAddress });
      throw new UnauthorizedException('Invalid email or password');
    }

    if (this.isAccountLocked(email)) {
      this.logAuditEvent(user.id, 'login_blocked', { email, reason: 'account_locked', ipAddress });
      throw new UnauthorizedException('Account is temporarily locked due to too many failed login attempts. Please try again later.');
    }

    if (!(await bcrypt.compare(password, user.passwordHash))) {
      this.handleFailedLogin(email);
      this.logAuditEvent(user.id, 'login_failed', { email, reason: 'invalid_password', ipAddress });
      throw new UnauthorizedException('Invalid email or password');
    }

    if (!user.isActive) {
      this.logAuditEvent(user.id, 'login_blocked', { email, reason: 'account_deactivated', ipAddress });
      throw new UnauthorizedException('Account is deactivated');
    }

    this.clearFailedLoginAttempts(email);
    await this.createSession(user.id, ipAddress, userAgent);

    await this.prisma.user.update({
      where: { id: user.id },
      data: { updatedAt: new Date() },
    });

    this.logAuditEvent(user.id, 'login_success', { email, ipAddress });

    const tokens = await this.generateTokens(user);

    return {
      user: this.sanitizeUser(user),
      ...tokens,
    };
  }

  async refreshToken(refreshToken: string) {
    try {
      const payload = this.jwtService.verify(refreshToken);
      
      if (payload.type !== 'refresh') {
        throw new UnauthorizedException('Invalid token type');
      }

      const user = await this.prisma.user.findUnique({
        where: { id: payload.sub },
      });

      if (!user || !user.isActive) {
        throw new UnauthorizedException('User not found or inactive');
      }

      const accessToken = this.jwtService.sign(
        {
          sub: user.id,
          email: user.email,
          role: user.role,
          type: 'access',
        },
        { expiresIn: '30m' },
      );

      return {
        accessToken,
        tokenType: 'bearer',
      };
    } catch (error) {
      throw new UnauthorizedException('Invalid or expired refresh token');
    }
  }

  async updateProfile(userId: string, updateProfileDto: UpdateProfileDto) {
    const user = await this.prisma.user.update({
      where: { id: userId },
      data: {
        ...updateProfileDto,
        updatedAt: new Date(),
      },
    });

    return this.sanitizeUser(user);
  }

  async changePassword(userId: string, changePasswordDto: ChangePasswordDto) {
    const { oldPassword, newPassword } = changePasswordDto;

    const user = await this.prisma.user.findUnique({
      where: { id: userId },
    });

    if (!user) {
      throw new BadRequestException('User not found');
    }

    if (!(await bcrypt.compare(oldPassword, user.passwordHash))) {
      throw new UnauthorizedException('Invalid old password');
    }

    const saltRounds = 12;
    const hashedPassword = await bcrypt.hash(newPassword, saltRounds);

    await this.prisma.user.update({
      where: { id: userId },
      data: {
        passwordHash: hashedPassword,
        updatedAt: new Date(),
      },
    });

    return { message: 'Password changed successfully' };
  }

  async getUserById(userId: string) {
    const user = await this.prisma.user.findUnique({
      where: { id: userId },
    });

    if (!user) {
      throw new BadRequestException('User not found');
    }

    return this.sanitizeUser(user);
  }

  async getUserPreferences(userId: string) {
    const preferences = await this.prisma.userPreferences.findUnique({
      where: { userId },
    });

    if (!preferences) {
      throw new BadRequestException('User preferences not found');
    }

    return preferences;
  }

  async updateUserPreferences(userId: string, preferencesData: any) {
    const preferences = await this.prisma.userPreferences.upsert({
      where: { userId },
      update: {
        ...preferencesData,
        updatedAt: new Date(),
      },
      create: {
        userId,
        theme: preferencesData.theme || 'dark',
        language: preferencesData.language || 'en',
        notifications: preferencesData.notifications,
        accessibilitySettings: preferencesData.accessibilitySettings,
      },
    });

    return preferences;
  }

  async getUserSettings(userId: string) {
    const settings = await this.prisma.userSettings.findUnique({
      where: { userId },
    });

    if (!settings) {
      throw new BadRequestException('User settings not found');
    }

    return settings;
  }

  async updateUserSettings(userId: string, settingsData: any) {
    const settings = await this.prisma.userSettings.upsert({
      where: { userId },
      update: {
        ...settingsData,
        updatedAt: new Date(),
      },
      create: {
        userId,
        privacySettings: settingsData.privacySettings,
        dataSharingSettings: settingsData.dataSharingSettings,
        apiSettings: settingsData.apiSettings,
      },
    });

    return settings;
  }

  async authenticateUser(email: string, password: string) {
    const user = await this.prisma.user.findUnique({
      where: { email },
    });

    if (!user || !(await bcrypt.compare(password, user.passwordHash))) {
      throw new UnauthorizedException('Invalid email or password');
    }

    if (!user.isActive) {
      throw new UnauthorizedException('Account is deactivated');
    }

    // Update last login
    await this.prisma.user.update({
      where: { id: user.id },
      data: { updatedAt: new Date() },
    });

    const tokens = await this.generateTokens(user);

    return {
      user: this.sanitizeUser(user),
      ...tokens,
    };
  }

  async validateUser(userId: string) {
    const user = await this.prisma.user.findFirst({
      where: { id: userId, isActive: true },
    });

    if (!user) {
      throw new UnauthorizedException('User not found or inactive');
    }

    return user;
  }

  private async generateTokens(user: any) {
    const payload = {
      sub: user.id,
      email: user.email,
      role: user.role,
      type: 'access',
    };

    const accessToken = this.jwtService.sign(payload, { expiresIn: '30m' });
    const refreshToken = this.jwtService.sign(
      {
        sub: user.id,
        type: 'refresh',
        jti: this.generateJti(),
      },
      { expiresIn: '30d' },
    );

    return {
      accessToken,
      refreshToken,
      tokenType: 'bearer',
    };
  }

  private sanitizeUser(user: any) {
    const { passwordHash, ...sanitized } = user;
    return sanitized;
  }

  private generateJti(): string {
    return Math.random().toString(36).substring(2) + Date.now().toString(36);
  }

  async requestPasswordReset(requestPasswordResetDto: RequestPasswordResetDto) {
    const { email } = requestPasswordResetDto;

    const user = await this.prisma.user.findUnique({
      where: { email },
    });

    if (!user) {
      return { message: 'If the email exists, a password reset link has been sent' };
    }

    const resetToken = this.jwtService.sign(
      { sub: user.id, type: 'password_reset' },
      { expiresIn: '1h' },
    );

    const resetUrl = `${this.configService.get<string>('FRONTEND_URL') || 'http://localhost:3000'}/reset-password?token=${resetToken}`;

    this.logger.log(`Password reset requested for ${email}`);
    this.logAuditEvent(user.id, 'password_reset_requested', { email });

    return {
      message: 'If the email exists, a password reset link has been sent',
      resetToken,
    };
  }

  async resetPassword(resetPasswordDto: ResetPasswordDto) {
    const { token, newPassword } = resetPasswordDto;

    try {
      const payload = this.jwtService.verify(token);
      
      if (payload.type !== 'password_reset') {
        throw new UnauthorizedException('Invalid token type');
      }

      const user = await this.prisma.user.findUnique({
        where: { id: payload.sub },
      });

      if (!user) {
        throw new BadRequestException('User not found');
      }

      const saltRounds = 12;
      const hashedPassword = await bcrypt.hash(newPassword, saltRounds);

      await this.prisma.user.update({
        where: { id: user.id },
        data: {
          passwordHash: hashedPassword,
          updatedAt: new Date(),
        },
      });

      this.logAuditEvent(user.id, 'password_reset_completed', { email: user.email });

      return { message: 'Password reset successfully' };
    } catch (error) {
      throw new UnauthorizedException('Invalid or expired reset token');
    }
  }

  async verifyEmail(verifyEmailDto: VerifyEmailDto) {
    const { token } = verifyEmailDto;

    try {
      const payload = this.jwtService.verify(token);
      
      if (payload.type !== 'email_verification') {
        throw new UnauthorizedException('Invalid token type');
      }

      const user = await this.prisma.user.findUnique({
        where: { id: payload.sub },
      });

      if (!user) {
        throw new BadRequestException('User not found');
      }

      if (user.emailVerified) {
        return { message: 'Email already verified' };
      }

      await this.prisma.user.update({
        where: { id: user.id },
        data: {
          emailVerified: true,
          updatedAt: new Date(),
        },
      });

      this.logAuditEvent(user.id, 'email_verified', { email: user.email });

      return { message: 'Email verified successfully' };
    } catch (error) {
      throw new UnauthorizedException('Invalid or expired verification token');
    }
  }

  async resendVerificationEmail(resendVerificationDto: ResendVerificationDto) {
    const { email } = resendVerificationDto;

    const user = await this.prisma.user.findUnique({
      where: { email },
    });

    if (!user) {
      return { message: 'If the email exists, a verification link has been sent' };
    }

    if (user.emailVerified) {
      return { message: 'Email already verified' };
    }

    await this.sendVerificationEmail(user.id, user.email);

    return { message: 'If the email exists, a verification link has been sent' };
  }

  private async sendVerificationEmail(userId: string, email: string) {
    const verificationToken = this.jwtService.sign(
      { sub: userId, type: 'email_verification' },
      { expiresIn: '24h' },
    );

    const verificationUrl = `${this.configService.get<string>('FRONTEND_URL') || 'http://localhost:3000'}/verify-email?token=${verificationToken}`;

    this.logger.log(`Verification email would be sent to ${email} with token: ${verificationToken}`);
  }

  private handleFailedLogin(email: string) {
    const attempts = this.failedLoginAttempts.get(email) || { count: 0 };
    attempts.count += 1;

    if (attempts.count >= this.MAX_LOGIN_ATTEMPTS) {
      attempts.lockedUntil = new Date(Date.now() + this.LOCKOUT_DURATION);
      this.logger.warn(`Account locked for ${email} due to ${attempts.count} failed login attempts`);
    }

    this.failedLoginAttempts.set(email, attempts);
  }

  private clearFailedLoginAttempts(email: string) {
    this.failedLoginAttempts.delete(email);
  }

  private isAccountLocked(email: string): boolean {
    const attempts = this.failedLoginAttempts.get(email);
    if (!attempts || !attempts.lockedUntil) {
      return false;
    }

    if (attempts.lockedUntil > new Date()) {
      return true;
    }

    this.failedLoginAttempts.delete(email);
    return false;
  }

  private async createSession(userId: string, ipAddress?: string, userAgent?: string) {
    const settings = await this.prisma.userSettings.findUnique({
      where: { userId },
    });

    const sessions = (settings?.apiSettings as any)?.sessions || [];
    const newSession = {
      id: this.generateJti(),
      ipAddress,
      userAgent,
      createdAt: new Date().toISOString(),
    };

    sessions.push(newSession);
    const recentSessions = sessions.slice(-10);

    await this.prisma.userSettings.upsert({
      where: { userId },
      update: {
        apiSettings: {
          ...(settings?.apiSettings as any || {}),
          sessions: recentSessions,
        },
      },
      create: {
        userId,
        apiSettings: {
          sessions: recentSessions,
        },
      },
    });
  }

  private logAuditEvent(userId: string | null, event: string, metadata: any) {
    this.logger.log(`[AUDIT] ${event} - User: ${userId || 'unknown'} - ${JSON.stringify(metadata)}`);
  }
}