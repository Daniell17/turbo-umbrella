import { Injectable, NotFoundException, ConflictException, ForbiddenException } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { Team, Player, User } from '../../common/entities';
import { CreateTeamDto, UpdateTeamDto } from './dto/team.dto';

@Injectable()
export class TeamsService {
  constructor(
    @InjectRepository(Team)
    private teamRepository: Repository<Team>,
    @InjectRepository(Player)
    private playerRepository: Repository<Player>,
    @InjectRepository(User)
    private userRepository: Repository<User>,
  ) {}

  async findAll(
    skip: number = 0,
    limit: number = 100,
    search?: string,
    league?: string,
    country?: string,
  ) {
    const query = this.teamRepository
      .createQueryBuilder('team')
      .leftJoinAndSelect('team.createdByUser', 'createdByUser')
      .where('team.isActive = :isActive', { isActive: true });

    if (search) {
      query.andWhere('team.name ILIKE :search', { search: `%${search}%` });
    }

    if (league) {
      query.andWhere('team.league = :league', { league });
    }

    if (country) {
      query.andWhere('team.country = :country', { country });
    }

    const [teams, total] = await query
      .orderBy('team.createdAt', 'DESC')
      .skip(skip)
      .limit(limit)
      .getManyAndCount();

    // Get player counts for each team
    const teamsWithPlayerCounts = await Promise.all(
      teams.map(async (team) => {
        const playerCount = await this.playerRepository.count({
          where: { teamId: team.id, isActive: true },
        });
        return { ...team, playerCount };
      }),
    );

    return {
      teams: teamsWithPlayerCounts,
      total,
      skip,
      limit,
    };
  }

  async findOne(id: string) {
    const team = await this.teamRepository.findOne({
      where: { id, isActive: true },
      relations: ['createdByUser', 'players'],
    });

    if (!team) {
      throw new NotFoundException('Team not found');
    }

    const playerCount = await this.playerRepository.count({
      where: { teamId: team.id, isActive: true },
    });

    return { ...team, playerCount };
  }

  async create(createTeamDto: CreateTeamDto, userId: string) {
    // Check if team name already exists
    const existingTeam = await this.teamRepository.findOne({
      where: { name: createTeamDto.name, isActive: true },
    });

    if (existingTeam) {
      throw new ConflictException('Team name already exists');
    }

    const team = this.teamRepository.create({
      ...createTeamDto,
      createdBy: userId,
    });

    return await this.teamRepository.save(team);
  }

  async update(id: string, updateTeamDto: UpdateTeamDto, userId: string, userRole: string) {
    const team = await this.teamRepository.findOne({
      where: { id, isActive: true },
    });

    if (!team) {
      throw new NotFoundException('Team not found');
    }

    // Check permissions
    if (team.createdBy !== userId && userRole !== 'admin') {
      throw new ForbiddenException('Not authorized to update this team');
    }

    Object.assign(team, updateTeamDto);
    team.updatedAt = new Date();

    return await this.teamRepository.save(team);
  }

  async remove(id: string, userId: string, userRole: string) {
    const team = await this.teamRepository.findOne({
      where: { id, isActive: true },
    });

    if (!team) {
      throw new NotFoundException('Team not found');
    }

    // Check permissions
    if (team.createdBy !== userId && userRole !== 'admin') {
      throw new ForbiddenException('Not authorized to delete this team');
    }

    // Soft delete
    team.isActive = false;
    team.updatedAt = new Date();

    await this.teamRepository.save(team);

    return { message: 'Team deleted successfully' };
  }

  async getTeamPlayers(
    teamId: string,
    skip: number = 0,
    limit: number = 100,
    position?: string,
  ) {
    const query = this.playerRepository
      .createQueryBuilder('player')
      .leftJoinAndSelect('player.team', 'team')
      .where('player.teamId = :teamId', { teamId })
      .andWhere('player.isActive = :isActive', { isActive: true })
      .andWhere('team.isActive = :teamActive', { teamActive: true });

    if (position) {
      query.andWhere('player.position = :position', { position });
    }

    const [players, total] = await query
      .orderBy('player.jerseyNumber', 'ASC')
      .skip(skip)
      .limit(limit)
      .getManyAndCount();

    return {
      players,
      total,
      skip,
      limit,
    };
  }
}
