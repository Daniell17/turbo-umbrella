import { Injectable, Logger } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { HttpService } from '@nestjs/axios';
import { firstValueFrom } from 'rxjs';

@Injectable()
export class ArchiveService {
    private readonly logger = new Logger(ArchiveService.name);
    private readonly pythonApiUrl: string;

    constructor(
        private httpService: HttpService,
        private configService: ConfigService,
    ) {
        this.pythonApiUrl = this.configService.get<string>('pythonApi.url');
    }

    async listMatches(query: any) {
        try {
            const params = new URLSearchParams();
            if (query.style) params.append('style', query.style);
            if (query.pressing) params.append('pressing', query.pressing);
            if (query.formation) params.append('formation', query.formation);
            if (query.competition) params.append('competition', query.competition);
            const qs = params.toString();
            const url = `${this.pythonApiUrl}/archive/matches${qs ? '?' + qs : ''}`;
            const response = await firstValueFrom(this.httpService.get(url));
            return response.data;
        } catch (error) {
            this.logger.error(`Failed to list archive matches: ${error.message}`);
            return { matches: [], total: 0 };
        }
    }

    async getMatch(matchId: string) {
        try {
            const response = await firstValueFrom(
                this.httpService.get(`${this.pythonApiUrl}/archive/matches/${matchId}`),
            );
            return response.data;
        } catch (error) {
            this.logger.error(`Failed to get archive match: ${error.message}`);
            throw error;
        }
    }
}
