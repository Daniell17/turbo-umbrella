import {
  Entity,
  PrimaryGeneratedColumn,
  Column,
  CreateDateColumn,
  UpdateDateColumn,
  ManyToOne,
  JoinColumn,
} from 'typeorm';
import { Analysis } from './analysis.entity';
import { User } from './user.entity';

@Entity('analysis_comments')
export class AnalysisComment {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ name: 'analysis_id' })
  analysisId: string;

  @Column({ name: 'user_id' })
  userId: string;

  @Column()
  content: string;

  @Column({ name: 'parent_comment_id', nullable: true })
  parentCommentId: string;

  @Column({ default: false })
  isResolved: boolean;

  @CreateDateColumn()
  createdAt: Date;

  @UpdateDateColumn()
  updatedAt: Date;

  // Relationships
  @ManyToOne(() => Analysis, analysis => analysis.comments)
  @JoinColumn({ name: 'analysis_id' })
  analysis: Analysis;

  @ManyToOne(() => User)
  @JoinColumn({ name: 'user_id' })
  user: User;

  @ManyToOne(() => AnalysisComment)
  @JoinColumn({ name: 'parent_comment_id' })
  parentComment: AnalysisComment;
}
