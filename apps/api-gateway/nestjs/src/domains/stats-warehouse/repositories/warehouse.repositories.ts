import { Injectable, Logger } from '@nestjs/common';
import { PrismaService } from '../../../common/prisma/prisma.service';

export type MetricRecord = Record<string, number>;

export type PlayerStatRow = {
  externalId: string;
  playerName: string;
  teamName?: string;
  league?: string;
  season: string;
  position?: string;
  minutes?: number;
  metrics: MetricRecord;
  source: string;
};

export type TeamStatRow = {
  externalId: string;
  teamName: string;
  league?: string;
  season: string;
  metrics: MetricRecord;
  source: string;
};

export type MatchStatRow = {
  externalId: string;
  competition: string;
  season: string;
  homeTeam: string;
  awayTeam: string;
  homeGoals?: number;
  awayGoals?: number;
  homeXg?: number;
  awayXg?: number;
  playedAt?: Date;
  metrics: MetricRecord;
  source: string;
};

export type MarketValueRow = {
  externalId: string;
  playerName: string;
  teamName?: string;
  league?: string;
  marketValueEur?: number;
  contractExpiry?: string;
  age?: number;
  position?: string;
  source?: string;
};

@Injectable()
export class PlayerStatsRepository {
  private readonly logger = new Logger(PlayerStatsRepository.name);

  constructor(private readonly prisma: PrismaService) {}

  async upsertBatch(rows: PlayerStatRow[]) {
    let synced = 0;
    for (const row of rows) {
      await this.prisma.playerSeasonStats.upsert({
        where: {
          externalId_season_source: {
            externalId: row.externalId,
            season: row.season,
            source: row.source,
          },
        },
        create: {
          externalId: row.externalId,
          playerName: row.playerName,
          teamName: row.teamName,
          league: row.league,
          season: row.season,
          position: row.position ?? 'Unknown',
          minutes: row.minutes ?? 0,
          metrics: row.metrics,
          source: row.source,
        },
        update: {
          playerName: row.playerName,
          teamName: row.teamName,
          league: row.league,
          position: row.position ?? 'Unknown',
          minutes: row.minutes ?? 0,
          metrics: row.metrics,
        },
      });
      synced += 1;
    }
    if (synced > 0) {
      this.logger.log(`Upserted ${synced} player stat rows (${rows[0]?.source ?? 'unknown'})`);
    }
    return { synced };
  }
}

@Injectable()
export class TeamSeasonStatsRepository {
  private readonly logger = new Logger(TeamSeasonStatsRepository.name);

  constructor(private readonly prisma: PrismaService) {}

  async upsertBatch(rows: TeamStatRow[]) {
    let synced = 0;
    for (const row of rows) {
      await this.prisma.teamSeasonStats.upsert({
        where: {
          externalId_season_source: {
            externalId: row.externalId,
            season: row.season,
            source: row.source,
          },
        },
        create: {
          externalId: row.externalId,
          teamName: row.teamName,
          league: row.league,
          season: row.season,
          metrics: row.metrics,
          source: row.source,
        },
        update: {
          teamName: row.teamName,
          league: row.league,
          metrics: row.metrics,
        },
      });
      synced += 1;
    }
    if (synced > 0) {
      this.logger.log(`Upserted ${synced} team stat rows (${rows[0]?.source ?? 'unknown'})`);
    }
    return { synced };
  }
}

@Injectable()
export class MatchSeasonStatsRepository {
  private readonly logger = new Logger(MatchSeasonStatsRepository.name);

  constructor(private readonly prisma: PrismaService) {}

  async upsertBatch(rows: MatchStatRow[]) {
    let synced = 0;
    for (const row of rows) {
      await this.prisma.matchSeasonStats.upsert({
        where: {
          externalId_season_source: {
            externalId: row.externalId,
            season: row.season,
            source: row.source,
          },
        },
        create: {
          externalId: row.externalId,
          competition: row.competition,
          season: row.season,
          homeTeam: row.homeTeam,
          awayTeam: row.awayTeam,
          homeGoals: row.homeGoals,
          awayGoals: row.awayGoals,
          homeXg: row.homeXg,
          awayXg: row.awayXg,
          playedAt: row.playedAt,
          metrics: row.metrics,
          source: row.source,
        },
        update: {
          homeGoals: row.homeGoals,
          awayGoals: row.awayGoals,
          homeXg: row.homeXg,
          awayXg: row.awayXg,
          playedAt: row.playedAt,
          metrics: row.metrics,
        },
      });
      synced += 1;
    }
    if (synced > 0) {
      this.logger.log(`Upserted ${synced} match stat rows (${rows[0]?.source ?? 'unknown'})`);
    }
    return { synced };
  }
}

@Injectable()
export class PlayerMarketValueRepository {
  private readonly logger = new Logger(PlayerMarketValueRepository.name);

  constructor(private readonly prisma: PrismaService) {}

  async upsertBatch(rows: MarketValueRow[]) {
    let synced = 0;
    for (const row of rows) {
      const source = row.source ?? 'transfermarkt';
      await this.prisma.playerMarketValue.upsert({
        where: { externalId_source: { externalId: row.externalId, source } },
        create: {
          externalId: row.externalId,
          playerName: row.playerName,
          teamName: row.teamName,
          league: row.league,
          marketValueEur: row.marketValueEur,
          contractExpiry: row.contractExpiry,
          age: row.age,
          position: row.position,
          source,
        },
        update: {
          playerName: row.playerName,
          teamName: row.teamName,
          league: row.league,
          marketValueEur: row.marketValueEur,
          contractExpiry: row.contractExpiry,
          age: row.age,
          position: row.position,
        },
      });
      synced += 1;
    }
    if (synced > 0) {
      this.logger.log(`Upserted ${synced} market value rows`);
    }
    return { synced };
  }
}
