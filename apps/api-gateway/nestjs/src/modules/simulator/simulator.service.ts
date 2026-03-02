import { Injectable, Logger } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { HttpService } from '@nestjs/axios';
import { firstValueFrom } from 'rxjs';

@Injectable()
export class SimulatorService {
    private readonly logger = new Logger(SimulatorService.name);
    private readonly pythonApiUrl: string;

    constructor(
        private httpService: HttpService,
        private configService: ConfigService,
    ) {
        this.pythonApiUrl = this.configService.get<string>('pythonApi.url');
    }

    async getStatus() {
        try {
            this.logger.log(`Fetching simulator status from Python API: ${this.pythonApiUrl}/simulator/`);
            const response = await firstValueFrom(
                this.httpService.get(`${this.pythonApiUrl}/simulator/`),
            );
            return response.data;
        } catch (error) {
            this.logger.error(`Failed to fetch simulator status: ${error.message}`);
            return {
                status: 'error',
                message: 'Could not connect to simulator engine',
                details: error.message,
            };
        }
    }

    async createScenario(data: any) {
        try {
            const response = await firstValueFrom(
                this.httpService.post(`${this.pythonApiUrl}/simulator/scenarios`, data),
            );
            return response.data;
        } catch (error) {
            this.logger.error(`Failed to create scenario: ${error.message}`);
            throw error;
        }
    }

    async listScenarios() {
        try {
            const response = await firstValueFrom(
                this.httpService.get(`${this.pythonApiUrl}/simulator/scenarios`),
            );
            return response.data;
        } catch (error) {
            this.logger.error(`Failed to list scenarios: ${error.message}`);
            return { scenarios: [] };
        }
    }

    async simulateMatch(data: any) {
        try {
            const response = await firstValueFrom(
                this.httpService.post(`${this.pythonApiUrl}/simulator/simulate`, data),
            );
            return response.data;
        } catch (error) {
            this.logger.error(`Simulation failed: ${error.message}`);
            throw error;
        }
    }

    async runSimulation(data: any) {
        try {
            this.logger.log(`Running simulation via Python API: ${this.pythonApiUrl}/simulator/run`);
            const response = await firstValueFrom(
                this.httpService.post(`${this.pythonApiUrl}/simulator/run`, data),
            );
            return response.data;
        } catch (error) {
            this.logger.error(`Simulation run failed: ${error.message}`);
            throw error;
        }
    }

    async getResults(simulationId: string) {
        try {
            const response = await firstValueFrom(
                this.httpService.get(`${this.pythonApiUrl}/simulator/results/${simulationId}`),
            );
            return response.data;
        } catch (error) {
            this.logger.error(`Failed to fetch simulation results: ${error.message}`);
            throw error;
        }
    }
}
