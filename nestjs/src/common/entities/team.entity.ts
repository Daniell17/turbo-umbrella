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
import { Player } from './player.entity';
import { Analysis } from './analysis.entity';

@Entity('teams')
export class Team {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column()
  name: string;

  @Column({ nullable: true })
  logoUrl: string;

  @Column({ nullable: true })
  foundedYear: number;

  @Column({ nullable: true })
  league: string;

  @Column({ nullable: true })
  country: string;

  @Column({ nullable: true })
  coachName: string;

  @Column({ nullable: true })
  formationPreference: string;

  @Column({ nullable: true })
  tacticalStyle: string;

  @Column({ name: 'created_by' })
  createdBy: string;

  @Column({ default: true })
  isActive: boolean;

  @CreateDateColumn()
  createdAt: Date;

  @UpdateDateColumn()
  updatedAt: Date;

  // Relationships
  @ManyToOne(() => User, user => user.teams)
  @JoinColumn({ name: 'created_by' })
  createdByUser: User;

  @OneToMany(() => Player, player => player.team)
  players: Player[];

  @OneToMany(() => Analysis, analysis => analysis.team)
  analyses: Analysis[];
}
