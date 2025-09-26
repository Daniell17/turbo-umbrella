import {
  Entity,
  PrimaryGeneratedColumn,
  Column,
  CreateDateColumn,
  UpdateDateColumn,
  ManyToOne,
  OneToMany,
  JoinColumn,
} from 'typeorm';
import { User } from './user.entity';
import { Team } from './team.entity';
import { AnalysisCollaborator } from './analysis-collaborator.entity';
import { AnalysisComment } from './analysis-comment.entity';

@Entity('analyses')
export class Analysis {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ name: 'user_id' })
  userId: string;

  @Column({ name: 'team_id', nullable: true })
  teamId: string;

  @Column()
  title: string;

  @Column({ nullable: true })
  description: string;

  @Column({ nullable: true })
  videoFilePath: string;

  @Column({ default: 'pending' })
  status: string; // pending, processing, completed, failed

  @Column({ default: 0 })
  progress: number; // 0-100

  @Column('jsonb', { nullable: true })
  results: any;

  @Column('jsonb', { nullable: true })
  metadata: any;

  @Column({ default: false })
  isPublic: boolean;

  @CreateDateColumn()
  createdAt: Date;

  @UpdateDateColumn()
  updatedAt: Date;

  @Column({ nullable: true })
  completedAt: Date;

  // Relationships
  @ManyToOne(() => User, user => user.analyses)
  @JoinColumn({ name: 'user_id' })
  user: User;

  @ManyToOne(() => Team, team => team.analyses)
  @JoinColumn({ name: 'team_id' })
  team: Team;

  @OneToMany(() => AnalysisCollaborator, collaborator => collaborator.analysis)
  collaborators: AnalysisCollaborator[];

  @OneToMany(() => AnalysisComment, comment => comment.analysis)
  comments: AnalysisComment[];
}
