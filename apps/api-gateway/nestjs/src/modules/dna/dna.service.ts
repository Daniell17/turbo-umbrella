import { Injectable, Logger } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { HttpService } from '@nestjs/axios';
import { firstValueFrom } from 'rxjs';

@Injectable()
export class DNAService {
    private readonly logger = new Logger(DNAService.name);
    private readonly pythonApiUrl: string;

    constructor(
        private httpService: HttpService,
        private configService: ConfigService,
    ) {
        this.pythonApiUrl = this.configService.get<string>('pythonApi.url');
    }

    async getDNAInfo() {
        try {
            this.logger.log(`Fetching DNA info from Python API: ${this.pythonApiUrl}/dna/`);
            const response = await firstValueFrom(
                this.httpService.get(`${this.pythonApiUrl}/dna/`),
            );
            return response.data;
        } catch (error) {
            this.logger.error(`Failed to fetch DNA info: ${error.message}`);
            return {
                status: 'error',
                message: 'Could not connect to DNA analysis engine',
                details: error.message,
            };
        }
    }
}
