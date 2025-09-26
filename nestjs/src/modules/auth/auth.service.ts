import { Injectable, UnauthorizedException, ConflictException, BadRequestException } from '@nestjs/common';
import { JwtService } from '@nestjs/jwt';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import * as bcrypt from 'bcryptjs';
import { User, UserPreferences, UserSettings } from '../../common/entities';
import { RegisterDto, LoginDto, UpdateProfileDto, ChangePasswordDto } from './dto/auth.dto';

@Injectable()
export class AuthService {
  constructor(
    @InjectRepository(User)
    private userRepository: Repository<User>,
    @InjectRepository(UserPreferences)
    private userPreferencesRepository: Repository<UserPreferences>,
    @InjectRepository(UserSettings)
    private userSettingsRepository: Repository<UserSettings>,
    private jwtService: JwtService,
  ) {}

  async register(registerDto: RegisterDto) {
    const { email, username, password, firstName, lastName, teamAffiliation } = registerDto;

    // Check if user already exists
    const existingUser = await this.userRepository.findOne({
      where: [{ email }, { username }],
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

    // Create user
    const user = this.userRepository.create({
      email,
      username,
      passwordHash: hashedPassword,
      firstName,
      lastName,
      teamAffiliation,
    });

    await this.userRepository.save(user);

    // Create default preferences
    const preferences = this.userPreferencesRepository.create({
      userId: user.id,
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
    });

    // Create default settings
    const settings = this.userSettingsRepository.create({
      userId: user.id,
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
    });

    await this.userPreferencesRepository.save(preferences);
    await this.userSettingsRepository.save(settings);

    // Generate tokens
    const tokens = await this.generateTokens(user);

    return {
      user: this.sanitizeUser(user),
      ...tokens,
    };
  }

  async login(loginDto: LoginDto) {
    const { email, password } = loginDto;

    const user = await this.userRepository.findOne({
      where: { email },
    });

    if (!user || !(await bcrypt.compare(password, user.passwordHash))) {
      throw new UnauthorizedException('Invalid email or password');
    }

    if (!user.isActive) {
      throw new UnauthorizedException('Account is deactivated');
    }

    // Update last login
    user.updatedAt = new Date();
    await this.userRepository.save(user);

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

      const user = await this.userRepository.findOne({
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
    const user = await this.userRepository.findOne({
      where: { id: userId },
    });

    if (!user) {
      throw new BadRequestException('User not found');
    }

    Object.assign(user, updateProfileDto);
    user.updatedAt = new Date();

    await this.userRepository.save(user);

    return this.sanitizeUser(user);
  }

  async changePassword(userId: string, changePasswordDto: ChangePasswordDto) {
    const { oldPassword, newPassword } = changePasswordDto;

    const user = await this.userRepository.findOne({
      where: { id: userId },
    });

    if (!user) {
      throw new BadRequestException('User not found');
    }

    if (!(await bcrypt.compare(oldPassword, user.passwordHash))) {
      throw new UnauthorizedException('Invalid old password');
    }

    const saltRounds = 12;
    user.passwordHash = await bcrypt.hash(newPassword, saltRounds);
    user.updatedAt = new Date();

    await this.userRepository.save(user);

    return { message: 'Password changed successfully' };
  }

  async getUserById(userId: string) {
    const user = await this.userRepository.findOne({
      where: { id: userId },
    });

    if (!user) {
      throw new BadRequestException('User not found');
    }

    return this.sanitizeUser(user);
  }

  async getUserPreferences(userId: string) {
    const preferences = await this.userPreferencesRepository.findOne({
      where: { userId },
    });

    if (!preferences) {
      throw new BadRequestException('User preferences not found');
    }

    return preferences;
  }

  async updateUserPreferences(userId: string, preferencesData: any) {
    let preferences = await this.userPreferencesRepository.findOne({
      where: { userId },
    });

    if (!preferences) {
      preferences = this.userPreferencesRepository.create({
        userId,
        theme: preferencesData.theme || 'dark',
        language: preferencesData.language || 'en',
        notifications: preferencesData.notifications,
        accessibilitySettings: preferencesData.accessibilitySettings,
      });
    } else {
      Object.assign(preferences, preferencesData);
      preferences.updatedAt = new Date();
    }

    await this.userPreferencesRepository.save(preferences);
    return preferences;
  }

  async getUserSettings(userId: string) {
    const settings = await this.userSettingsRepository.findOne({
      where: { userId },
    });

    if (!settings) {
      throw new BadRequestException('User settings not found');
    }

    return settings;
  }

  async updateUserSettings(userId: string, settingsData: any) {
    let settings = await this.userSettingsRepository.findOne({
      where: { userId },
    });

    if (!settings) {
      settings = this.userSettingsRepository.create({
        userId,
        privacySettings: settingsData.privacySettings,
        dataSharingSettings: settingsData.dataSharingSettings,
        apiSettings: settingsData.apiSettings,
      });
    } else {
      Object.assign(settings, settingsData);
      settings.updatedAt = new Date();
    }

    await this.userSettingsRepository.save(settings);
    return settings;
  }

  async authenticateUser(email: string, password: string) {
    const user = await this.userRepository.findOne({
      where: { email },
    });

    if (!user || !(await bcrypt.compare(password, user.passwordHash))) {
      throw new UnauthorizedException('Invalid email or password');
    }

    if (!user.isActive) {
      throw new UnauthorizedException('Account is deactivated');
    }

    // Update last login
    user.updatedAt = new Date();
    await this.userRepository.save(user);

    const tokens = await this.generateTokens(user);

    return {
      user: this.sanitizeUser(user),
      ...tokens,
    };
  }

  async validateUser(userId: string) {
    const user = await this.userRepository.findOne({
      where: { id: userId, isActive: true },
    });

    if (!user) {
      throw new UnauthorizedException('User not found or inactive');
    }

    return user;
  }

  private async generateTokens(user: User) {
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

  private sanitizeUser(user: User) {
    const { passwordHash, ...sanitized } = user;
    return sanitized;
  }

  private generateJti(): string {
    return Math.random().toString(36).substring(2) + Date.now().toString(36);
  }
}