import { Module } from '@nestjs/common';
import { AuthModule } from '../modules/auth/auth.module';
import { AnalysisModule } from '../modules/analysis/analysis.module';
import { IntelligenceModule } from './intelligence/intelligence.module';
import { FootballModule } from '../modules/football/football.module';
import { TeamsModule } from '../modules/teams/teams.module';
import { PlayersModule } from '../modules/players/players.module';
import { StatsWarehouseModule } from './stats-warehouse/stats-warehouse.module';
import { UnderstatModule } from '../modules/understat/understat.module';
import { FbrefModule } from '../modules/fbref/fbref.module';
import { IngestionModule } from '../modules/ingestion/ingestion.module';
import { RecruitmentModule } from '../modules/recruitment/recruitment.module';
import { ScoutingModule } from '../modules/scouting/scouting.module';
import { TrainingModule } from '../modules/training/training.module';
import { SystemModule } from '../modules/system/system.module';
import { NotificationsModule } from '../modules/notifications/notifications.module';
import { ExportModule } from '../modules/export/export.module';
import { FiltersModule } from '../modules/filters/filters.module';
import { AnalyticsModule } from '../modules/analytics/analytics.module';
import { SearchModule } from '../modules/search/search.module';
import { CollaborationModule } from '../modules/collaboration/collaboration.module';
import { WebSocketModule } from '../modules/websocket/websocket.module';
import { QStashModule } from '../modules/qstash/qstash.module';
import { UsersModule } from '../modules/users/users.module';
import { OrganizationsModule } from '../modules/organizations/organizations.module';
import { AssistantModule } from '../modules/assistant/assistant.module';
import { DatasetsModule } from '../modules/datasets/datasets.module';

@Module({
  imports: [
    AuthModule,
    AnalysisModule,
    IntelligenceModule,
    FootballModule,
    TeamsModule,
    PlayersModule,
    StatsWarehouseModule,
    UnderstatModule,
    FbrefModule,
    IngestionModule,
    RecruitmentModule,
    ScoutingModule,
    TrainingModule,
    SystemModule,
    NotificationsModule,
    ExportModule,
    FiltersModule,
    AnalyticsModule,
    SearchModule,
    CollaborationModule,
    WebSocketModule,
    QStashModule,
    UsersModule,
    OrganizationsModule,
    AssistantModule,
    DatasetsModule,
  ],
  exports: [
    AuthModule,
    AnalysisModule,
    IntelligenceModule,
    FootballModule,
    StatsWarehouseModule,
    IngestionModule,
    RecruitmentModule,
    OrganizationsModule,
  ],
})
export class DomainsModule {}
