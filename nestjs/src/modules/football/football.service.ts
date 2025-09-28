import { Injectable, Logger, HttpException, HttpStatus } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { HttpService } from '@nestjs/axios';
import { firstValueFrom } from 'rxjs';
import { 
  LiveMatchesResponseDto, 
  GetLiveMatchesQueryDto, 
  GetMatchesByDateQueryDto,
  GetTeamMatchesQueryDto 
} from './dto/football.dto';

@Injectable()
export class FootballService {
  private readonly logger = new Logger(FootballService.name);
  private readonly baseUrl: string;
  private readonly apiKey: string;
  private readonly timeout: number;

  constructor(
    private readonly httpService: HttpService,
    private readonly configService: ConfigService,
  ) {
    this.baseUrl = this.configService.get<string>('apiFootball.baseUrl');
    this.apiKey = this.configService.get<string>('apiFootball.apiKey');
    this.timeout = this.configService.get<number>('apiFootball.timeout');
  }

  private getHeaders() {
    return {
      'x-apisports-key': this.apiKey,
      'Content-Type': 'application/json',
    };
  }

  private buildQueryParams(params: Record<string, any>): string {
    const queryParams = new URLSearchParams();
    
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== '') {
        queryParams.append(key, value.toString());
      }
    });

    return queryParams.toString();
  }

  private async makeApiRequest(endpoint: string, params: Record<string, any> = {}): Promise<any> {
    try {
      const queryString = this.buildQueryParams(params);
      const url = `${this.baseUrl}${endpoint}${queryString ? `?${queryString}` : ''}`;
      
      this.logger.debug(`Making API request to: ${url}`);

      const response = await firstValueFrom(
        this.httpService.get(url, {
          headers: this.getHeaders(),
          timeout: this.timeout,
        })
      );

      if (response.data.errors && response.data.errors.length > 0) {
        this.logger.error('API Football errors:', response.data.errors);
        throw new HttpException(
          `API Football errors: ${response.data.errors.join(', ')}`,
          HttpStatus.BAD_REQUEST,
        );
      }

      return response.data;
    } catch (error) {
      this.logger.error(`API request failed: ${error.message}`, error.stack);
      
      if (error.response) {
        throw new HttpException(
          `API Football request failed: ${error.response.data?.message || error.message}`,
          error.response.status || HttpStatus.INTERNAL_SERVER_ERROR,
        );
      }
      
      throw new HttpException(
        `API Football request failed: ${error.message}`,
        HttpStatus.INTERNAL_SERVER_ERROR,
      );
    }
  }

  async getLiveMatches(query: GetLiveMatchesQueryDto): Promise<LiveMatchesResponseDto> {
    this.logger.log('Fetching live matches');
    
    const params: Record<string, any> = {
      live: 'all',
    };

    if (query.league) {
      params.league = query.league;
    }
    if (query.season) {
      params.season = query.season;
    }
    if (query.timezone) {
      params.timezone = query.timezone;
    }

    return this.makeApiRequest('/fixtures', params);
  }

  async getMatchesByDate(query: GetMatchesByDateQueryDto): Promise<LiveMatchesResponseDto> {
    this.logger.log('Fetching matches by date');
    
    const params: Record<string, any> = {};

    if (query.date) {
      params.date = query.date;
    } else {
      // Default to today's date if not provided
      params.date = new Date().toISOString().split('T')[0];
    }

    if (query.league) {
      params.league = query.league;
    }
    if (query.season) {
      params.season = query.season;
    }
    if (query.timezone) {
      params.timezone = query.timezone;
    }

    return this.makeApiRequest('/fixtures', params);
  }

  async getMatchById(matchId: number): Promise<LiveMatchesResponseDto> {
    this.logger.log(`Fetching match by ID: ${matchId}`);
    
    return this.makeApiRequest('/fixtures', { id: matchId });
  }

  async getTeamMatches(teamId: number, query: GetTeamMatchesQueryDto): Promise<LiveMatchesResponseDto> {
    this.logger.log(`Fetching matches for team ID: ${teamId}`);
    
    const params: Record<string, any> = {
      team: teamId,
    };

    if (query.season) {
      params.season = query.season;
    }
    if (query.last) {
      params.last = query.last;
    }
    if (query.next) {
      params.next = query.next;
    }

    return this.makeApiRequest('/fixtures', params);
  }

  async getLeagues(): Promise<any> {
    this.logger.log('Fetching leagues');
    
    return this.makeApiRequest('/leagues');
  }

  async getTeams(leagueId?: number, season?: number): Promise<any> {
    this.logger.log('Fetching teams');
    
    const params: Record<string, any> = {};

    if (leagueId) {
      params.league = leagueId;
    }
    if (season) {
      params.season = season;
    }

    return this.makeApiRequest('/teams', params);
  }

  async getStandings(leagueId: number, season: number): Promise<any> {
    this.logger.log(`Fetching standings for league ${leagueId}, season ${season}`);
    
    return this.makeApiRequest('/standings', {
      league: leagueId,
      season: season,
    });
  }

  async getTopScorers(leagueId: number, season: number): Promise<any> {
    this.logger.log(`Fetching top scorers for league ${leagueId}, season ${season}`);
    
    return this.makeApiRequest('/players/topscorers', {
      league: leagueId,
      season: season,
    });
  }

  async getTopAssists(leagueId: number, season: number): Promise<any> {
    this.logger.log(`Fetching top assists for league ${leagueId}, season ${season}`);
    
    return this.makeApiRequest('/players/topassists', {
      league: leagueId,
      season: season,
    });
  }
}
