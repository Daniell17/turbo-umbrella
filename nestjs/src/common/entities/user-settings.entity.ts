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

@Entity('user_settings')
export class UserSettings {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ name: 'user_id' })
  userId: string;

  @Column('jsonb', { nullable: true })
  privacySettings: {
    profileVisibility: string;
    analysisVisibility: string;
    showEmail: boolean;
  };

  @Column('jsonb', { nullable: true })
  dataSharingSettings: {
    shareAnalytics: boolean;
    shareImprovements: boolean;
  };

  @Column('jsonb', { nullable: true })
  apiSettings: {
    rateLimit: number;
    apiKeyEnabled: boolean;
  };

  @CreateDateColumn()
  createdAt: Date;

  @UpdateDateColumn()
  updatedAt: Date;

  // Relationships
  @OneToOne(() => User, user => user.settings)
  @JoinColumn({ name: 'user_id' })
  user: User;
}
