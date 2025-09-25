import {
  Entity,
  PrimaryGeneratedColumn,
  Column,
  CreateDateColumn,
  UpdateDateColumn,
  OneToOne,
  JoinColumn,
} from 'typeorm';
import { User } from './user.entity';

@Entity('user_preferences')
export class UserPreferences {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ name: 'user_id' })
  userId: string;

  @Column({ default: 'dark' })
  theme: string;

  @Column({ default: 'en' })
  language: string;

  @Column('jsonb', { nullable: true })
  notifications: {
    email: boolean;
    push: boolean;
    analysisComplete: boolean;
    collaborationInvite: boolean;
    systemUpdates: boolean;
  };

  @Column('jsonb', { nullable: true })
  accessibilitySettings: {
    highContrast: boolean;
    largeText: boolean;
    screenReader: boolean;
  };

  @CreateDateColumn()
  createdAt: Date;

  @UpdateDateColumn()
  updatedAt: Date;

  // Relationships
  @OneToOne(() => User, user => user.preferences)
  @JoinColumn({ name: 'user_id' })
  user: User;
}
