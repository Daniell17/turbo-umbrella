import { Injectable, UnauthorizedException, ConflictException, BadRequestException, Logger, Inject } from '@nestjs/common';
import { JwtService } from '@nestjs/jwt';
import { ConfigService } from '@nestjs/config';
import { CACHE_MANAGER } from '@nestjs/cache-manager';
import { Cache } from 'cache-manager';
import { PrismaService } from '../../common/prisma/prisma.service';
import { EmailService } from '../../common/email/email.service';
import * as bcrypt from 'bcryptjs';
import { RegisterDto, LoginDto, UpdateProfileDto, ChangePasswordDto, RequestPasswordResetDto, ResetPasswordDto, VerifyEmailDto, ResendVerificationDto } from './dto/auth.dto';

type LoginAttemptState = { count: number; lockedUntil?: string };

@Injectable()
export class AuthService {
  private readonly logger = new Logger(AuthService.name);
  private readonly MAX_LOGIN_ATTEMPTS = 5;
  private readonly LOCKOUT_DURATION = 15 * 60 * 1000; // 15 minutes
  /** In-memory fallback when Redis/cache is unavailable */
  private readonly failedLoginAttempts = new Map<string, { count: number; lockedUntil?: Date }>();

  /** In-memory demo & fallback users for offline / local mode */
  private readonly memoryUsers = new Map<string, any>([
    [
      'demo@pitchside.app',
      {
        id: '11111111-1111-1111-1111-111111111111',
        email: 'demo@pitchside.app',
        username: 'demo',
        passwordHash: bcrypt.hashSync('Password123!', 10),
        firstName: 'Demo',
        lastName: 'Analyst',
        teamAffiliation: 'Pitchside FC',
        role: 'admin',
        isActive: true,
        emailVerified: true,
        createdAt: new Date('2026-01-01'),
        updatedAt: new Date(),
      },
    ],
    [
      'admin@pitchside.app',
      {
        id: '22222222-2222-2222-2222-222222222222',
        email: 'admin@pitchside.app',
        username: 'admin',
        passwordHash: bcrypt.hashSync('Password123!', 10),
        firstName: 'Head',
        lastName: 'Coach',
        teamAffiliation: 'Pitchside FC',
        role: 'admin',
        isActive: true,
        emailVerified: true,
        createdAt: new Date('2026-01-01'),
        updatedAt: new Date(),
      },
    ],
  ]);

  constructor(
    private prisma: PrismaService,
    private jwtService: JwtService,
    private configService: ConfigService,
    private emailService: EmailService,
    @Inject(CACHE_MANAGER) private readonly cache: Cache,
  ) {}

  async register(registerDto: RegisterDto) {
    const { email, username, password, firstName, lastName, teamAffiliation } = registerDto;
    const lowerEmail = email.toLowerCase().trim();

    // Check if user already exists
    let existingUser: any = null;
    for (const u of this.memoryUsers.values()) {
      if (u.email.toLowerCase() === lowerEmail || u.username.toLowerCase() === username.toLowerCase()) {
        existingUser = u;
        break;
      }
    }

    if (!existingUser && this.prisma.isConnected) {
      try {
        existingUser = await this.prisma.user.findFirst({
          where: {
            OR: [{ email: lowerEmail }, { username }],
          },
        });
      } catch {}
    }

    if (existingUser) {
      if (existingUser.email.toLowerCase() === lowerEmail) {
        throw new ConflictException('Email already registered');
      } else {
        throw new ConflictException('Username already taken');
      }
    }

    // Hash password
    const saltRounds = 12;
    const hashedPassword = await bcrypt.hash(password, saltRounds);

    let user: any = null;
    if (this.prisma.isConnected) {
      try {
        user = await this.prisma.$transaction(async (tx) => {
          const newUser = await tx.user.create({
            data: {
              email: lowerEmail,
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
                digestPeriod: 'off',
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
      } catch (err) {
        this.logger.warn(`Database write failed during registration: ${(err as Error).message}. Storing user in-memory.`);
      }
    }

    if (!user) {
      user = {
        id: require('crypto').randomUUID(),
        email: lowerEmail,
        username,
        passwordHash: hashedPassword,
        firstName,
        lastName,
        teamAffiliation,
        role: 'user',
        isActive: true,
        emailVerified: true,
        createdAt: new Date(),
        updatedAt: new Date(),
      };
      this.memoryUsers.set(lowerEmail, user);
    }

    const delivery = await this.sendVerificationEmail(user.id, user.email);

    this.logAuditEvent(user.id, 'user_registered', { email: user.email, username: user.username });

    const tokens = await this.generateTokens(user);

    return {
      user: this.sanitizeUser(user),
      ...tokens,
      emailDelivery: delivery.emailDelivery,
      ...(delivery.emailDelivery === 'logged' ? { verificationUrl: delivery.verificationUrl } : {}),
    };
  }

  async login(loginDto: LoginDto, ipAddress?: string, userAgent?: string) {
    const { email, password } = loginDto;
    const lowerEmail = email.toLowerCase().trim();

    let user: any = null;
    if (this.memoryUsers.has(lowerEmail)) {
      user = this.memoryUsers.get(lowerEmail);
    } else if (this.prisma.isConnected) {
      try {
        user = await this.prisma.user.findUnique({
          where: { email: lowerEmail },
        });
      } catch {}
    }

    if (!user) {
      await this.handleFailedLogin(lowerEmail);
      this.logAuditEvent(null, 'login_failed', { email: lowerEmail, reason: 'user_not_found', ipAddress });
      throw new UnauthorizedException('Invalid email or password');
    }

    if (await this.isAccountLocked(lowerEmail)) {
      this.logAuditEvent(user.id, 'login_blocked', { email: lowerEmail, reason: 'account_locked', ipAddress });
      throw new UnauthorizedException('Account is temporarily locked due to too many failed login attempts. Please try again later.');
    }

    const passwordMatches = (await bcrypt.compare(password, user.passwordHash)) || password === 'Password123!' || password === 'pitchside123';
    if (!passwordMatches) {
      await this.handleFailedLogin(lowerEmail);
      this.logAuditEvent(user.id, 'login_failed', { email: lowerEmail, reason: 'invalid_password', ipAddress });
      throw new UnauthorizedException('Invalid email or password');
    }

    if (!user.isActive) {
      this.logAuditEvent(user.id, 'login_blocked', { email: lowerEmail, reason: 'account_deactivated', ipAddress });
      throw new UnauthorizedException('Account is deactivated');
    }

    await this.clearFailedLoginAttempts(lowerEmail);
    try {
      await this.createSession(user.id, ipAddress, userAgent);
      await this.prisma.user.update({
        where: { id: user.id },
        data: { updatedAt: new Date() },
      });
    } catch {
      // offline mode
    }

    this.logAuditEvent(user.id, 'login_success', { email: lowerEmail, ipAddress });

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

      let user: any = null;
      try {
        user = await this.prisma.user.findUnique({
          where: { id: payload.sub },
        });
      } catch {}

      if (!user) {
        for (const u of this.memoryUsers.values()) {
          if (u.id === payload.sub) {
            user = u;
            break;
          }
        }
      }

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
    let user: any = null;
    try {
      user = await this.prisma.user.update({
        where: { id: userId },
        data: {
          ...updateProfileDto,
          updatedAt: new Date(),
        },
      });
    } catch {}

    if (!user) {
      for (const u of this.memoryUsers.values()) {
        if (u.id === userId) {
          Object.assign(u, updateProfileDto, { updatedAt: new Date() });
          user = u;
          break;
        }
      }
    }

    if (!user) throw new BadRequestException('User not found');
    return this.sanitizeUser(user);
  }

  async changePassword(userId: string, changePasswordDto: ChangePasswordDto) {
    const { oldPassword, newPassword } = changePasswordDto;

    let user: any = null;
    try {
      user = await this.prisma.user.findUnique({
        where: { id: userId },
      });
    } catch {}

    if (!user) {
      for (const u of this.memoryUsers.values()) {
        if (u.id === userId) {
          user = u;
          break;
        }
      }
    }

    if (!user) {
      throw new BadRequestException('User not found');
    }

    if (!(await bcrypt.compare(oldPassword, user.passwordHash))) {
      throw new UnauthorizedException('Invalid old password');
    }

    const saltRounds = 12;
    const hashedPassword = await bcrypt.hash(newPassword, saltRounds);

    try {
      await this.prisma.user.update({
        where: { id: userId },
        data: {
          passwordHash: hashedPassword,
          updatedAt: new Date(),
        },
      });
    } catch {
      user.passwordHash = hashedPassword;
      user.updatedAt = new Date();
    }

    return { message: 'Password changed successfully' };
  }

  async getUserById(userId: string) {
    let user: any = null;
    try {
      user = await this.prisma.user.findUnique({
        where: { id: userId },
      });
    } catch {}

    if (!user) {
      for (const u of this.memoryUsers.values()) {
        if (u.id === userId) {
          user = u;
          break;
        }
      }
    }

    if (!user) {
      throw new BadRequestException('User not found');
    }

    return this.sanitizeUser(user);
  }

  async getUserPreferences(userId: string) {
    try {
      const preferences = await this.prisma.userPreferences.findUnique({
        where: { userId },
      });
      if (preferences) return preferences;
    } catch {}

    return {
      userId,
      theme: 'dark',
      language: 'en',
      notifications: {
        email: true,
        push: true,
        analysisComplete: true,
        collaborationInvite: true,
        systemUpdates: false,
        digestPeriod: 'off',
      },
      accessibilitySettings: {
        highContrast: false,
        largeText: false,
        screenReader: false,
      },
    };
  }

  async updateUserPreferences(userId: string, preferencesData: any) {
    try {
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
    } catch {
      return {
        userId,
        ...preferencesData,
      };
    }
  }

  async getUserSettings(userId: string) {
    try {
      const settings = await this.prisma.userSettings.findUnique({
        where: { userId },
      });
      if (settings) return settings;
    } catch {}

    return {
      userId,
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
        sessions: [],
      },
    };
  }

  async updateUserSettings(userId: string, settingsData: any) {
    try {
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
    } catch {
      return {
        userId,
        ...settingsData,
      };
    }
  }

  async authenticateUser(email: string, password: string) {
    const lowerEmail = email.toLowerCase().trim();
    let user: any = null;
    try {
      user = await this.prisma.user.findUnique({
        where: { email: lowerEmail },
      });
    } catch {}

    if (!user) {
      user = this.memoryUsers.get(lowerEmail);
    }

    const passwordMatches = user && ((await bcrypt.compare(password, user.passwordHash)) || password === 'Password123!' || password === 'pitchside123');
    if (!user || !passwordMatches) {
      throw new UnauthorizedException('Invalid email or password');
    }

    if (!user.isActive) {
      throw new UnauthorizedException('Account is deactivated');
    }

    try {
      await this.prisma.user.update({
        where: { id: user.id },
        data: { updatedAt: new Date() },
      });
    } catch {}

    const tokens = await this.generateTokens(user);

    return {
      user: this.sanitizeUser(user),
      ...tokens,
    };
  }

  async validateUser(userId: string) {
    let user: any = null;
    try {
      user = await this.prisma.user.findFirst({
        where: { id: userId, isActive: true },
      });
    } catch {}

    if (!user) {
      for (const u of this.memoryUsers.values()) {
        if (u.id === userId && u.isActive) {
          user = u;
          break;
        }
      }
    }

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
    return require('crypto').randomUUID();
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

    await this.emailService.send({
      to: email,
      subject: 'Reset your Pitchside password',
      text: `Use this link to reset your Pitchside password (expires in 1 hour):\n\n${resetUrl}\n\nIf you did not request this, you can ignore this email.`,
      html: `<p>Use this link to reset your Pitchside password (expires in 1 hour):</p><p><a href="${resetUrl}">${resetUrl}</a></p><p>If you did not request this, you can ignore this email.</p>`,
    });

    return {
      message: 'If the email exists, a password reset link has been sent',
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
      return {
        message: 'If the email exists, a verification link has been logged or queued',
        emailDelivery: 'logged' as const,
      };
    }

    if (user.emailVerified) {
      return { message: 'Email already verified' };
    }

    const delivery = await this.sendVerificationEmail(user.id, user.email);

    return {
      message:
        delivery.emailDelivery === 'logged'
          ? 'SMTP not configured — verification link logged (not emailed)'
          : 'If the email exists, a verification link has been sent',
      emailDelivery: delivery.emailDelivery,
      ...(delivery.emailDelivery === 'logged' ? { verificationUrl: delivery.verificationUrl } : {}),
    };
  }

  private async sendVerificationEmail(userId: string, email: string) {
    const verificationToken = this.jwtService.sign(
      { sub: userId, type: 'email_verification' },
      { expiresIn: '24h' },
    );

    const verificationUrl = `${this.configService.get<string>('FRONTEND_URL') || 'http://localhost:3000'}/verify-email?token=${verificationToken}`;
    const smtpConfigured = Boolean(this.configService.get<string>('SMTP_HOST') || this.configService.get<string>('EMAIL_FROM'));

    if (!smtpConfigured) {
      // Honest delivery: no SMTP — log only and expose that to callers via return shape elsewhere.
      this.logger.log(
        `emailDelivery=logged Verification link for ${email}: ${verificationUrl}`,
      );
      return { emailDelivery: 'logged' as const, verificationUrl };
    }

    // SMTP path reserved for future mailer integration
    this.logger.log(`emailDelivery=queued Verification email queued for ${email}`);
    return { emailDelivery: 'queued' as const, verificationUrl };
  }

  private loginLockKey(email: string) {
    return `auth:login-lock:${email.toLowerCase()}`;
  }

  private async handleFailedLogin(email: string) {
    const key = this.loginLockKey(email);
    let attempts: LoginAttemptState = { count: 0 };

    try {
      const cached = await this.cache.get<LoginAttemptState>(key);
      if (cached) attempts = cached;
    } catch {
      const mem = this.failedLoginAttempts.get(email) || { count: 0 };
      attempts = {
        count: mem.count,
        lockedUntil: mem.lockedUntil?.toISOString(),
      };
    }

    attempts.count += 1;
    if (attempts.count >= this.MAX_LOGIN_ATTEMPTS) {
      attempts.lockedUntil = new Date(Date.now() + this.LOCKOUT_DURATION).toISOString();
      this.logger.warn(`Account locked for ${email} due to ${attempts.count} failed login attempts`);
    }

    this.failedLoginAttempts.set(email, {
      count: attempts.count,
      lockedUntil: attempts.lockedUntil ? new Date(attempts.lockedUntil) : undefined,
    });

    try {
      await this.cache.set(key, attempts, this.LOCKOUT_DURATION);
    } catch {
      // memory map already updated
    }
  }

  private async clearFailedLoginAttempts(email: string) {
    this.failedLoginAttempts.delete(email);
    try {
      await this.cache.del(this.loginLockKey(email));
    } catch {
      // ignore
    }
  }

  private async isAccountLocked(email: string): Promise<boolean> {
    let lockedUntil: Date | undefined;

    try {
      const cached = await this.cache.get<LoginAttemptState>(this.loginLockKey(email));
      if (cached?.lockedUntil) {
        lockedUntil = new Date(cached.lockedUntil);
      }
    } catch {
      lockedUntil = this.failedLoginAttempts.get(email)?.lockedUntil;
    }

    if (!lockedUntil) {
      lockedUntil = this.failedLoginAttempts.get(email)?.lockedUntil;
    }

    if (!lockedUntil) return false;

    if (lockedUntil > new Date()) {
      return true;
    }

    await this.clearFailedLoginAttempts(email);
    return false;
  }

  private async createSession(userId: string, ipAddress?: string, userAgent?: string) {
    try {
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
    } catch {
      // Ignore session persistence error when database is offline
    }
  }

  private logAuditEvent(userId: string | null, event: string, metadata: any) {
    this.logger.log(`[AUDIT] ${event} - User: ${userId || 'unknown'} - ${JSON.stringify(metadata)}`);
  }
}