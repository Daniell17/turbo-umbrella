import { Injectable, Logger, UnauthorizedException } from '@nestjs/common';
import { JwtService } from '@nestjs/jwt';
import * as bcrypt from 'bcryptjs';

export interface User {
  id: string;
  email: string;
  password: string;
  fullName: string;
}

@Injectable()
export class AuthService {
  private readonly logger = new Logger(AuthService.name);
  
  // In-memory user storage (replace with database in production)
  private users: User[] = [
    {
      id: '1',
      email: 'admin@football-analysis.com',
      password: '$2a$10$rQZ8KqKqKqKqKqKqKqKqKqKqKqKqKqKqKqKqKqKqKqKqKqKqKqKqKq', // 'admin123'
      fullName: 'Admin User',
    },
  ];

  constructor(private readonly jwtService: JwtService) {}

  async validateUser(email: string, password: string): Promise<any> {
    const user = this.users.find(u => u.email === email);
    if (user && await bcrypt.compare(password, user.password)) {
      const { password: _, ...result } = user;
      return result;
    }
    return null;
  }

  async login(user: any): Promise<{ access_token: string; user: any }> {
    const payload = { email: user.email, sub: user.id };
    const access_token = this.jwtService.sign(payload);
    
    this.logger.log(`User ${user.email} logged in successfully`);
    
    return {
      access_token,
      user: {
        id: user.id,
        email: user.email,
        fullName: user.fullName,
      },
    };
  }

  async register(registerDto: { email: string; password: string; fullName: string }): Promise<any> {
    const { email, password, fullName } = registerDto;
    
    // Check if user already exists
    const existingUser = this.users.find(u => u.email === email);
    if (existingUser) {
      throw new UnauthorizedException('User already exists');
    }
    
    // Hash password
    const hashedPassword = await bcrypt.hash(password, 10);
    
    // Create new user
    const newUser: User = {
      id: (this.users.length + 1).toString(),
      email,
      password: hashedPassword,
      fullName,
    };
    
    this.users.push(newUser);
    
    this.logger.log(`New user registered: ${email}`);
    
    // Return user without password
    const { password: _, ...result } = newUser;
    return result;
  }

  async validateToken(token: string): Promise<any> {
    try {
      const payload = this.jwtService.verify(token);
      const user = this.users.find(u => u.id === payload.sub);
      if (user) {
        const { password: _, ...result } = user;
        return result;
      }
      return null;
    } catch (error) {
      return null;
    }
  }
}
