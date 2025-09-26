import {
  Entity,
  PrimaryGeneratedColumn,
  Column,
  CreateDateColumn,
  ManyToOne,
  JoinColumn,
} from 'typeorm';
import { Analysis } from './analysis.entity';
import { User } from './user.entity';

@Entity('analysis_collaborators')
export class AnalysisCollaborator {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ name: 'analysis_id' })
  analysisId: string;

  @Column({ name: 'user_id' })
  userId: string;

  @Column({ default: 'viewer' })
  role: string; // viewer, editor, admin

  @Column({ name: 'invited_by', nullable: true })
  invitedBy: string;

  @CreateDateColumn()
  invitedAt: Date;

  @Column({ nullable: true })
  acceptedAt: Date;

  @Column({ default: 'pending' })
  status: string; // pending, accepted, declined

  // Relationships
  @ManyToOne(() => Analysis, analysis => analysis.collaborators)
  @JoinColumn({ name: 'analysis_id' })
  analysis: Analysis;

  @ManyToOne(() => User)
  @JoinColumn({ name: 'user_id' })
  user: User;

  @ManyToOne(() => User)
  @JoinColumn({ name: 'invited_by' })
  inviter: User;
}
