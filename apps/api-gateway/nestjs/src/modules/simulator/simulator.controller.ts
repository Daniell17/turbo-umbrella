import { Controller, Get, Post, Body, Param, UseGuards } from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiBearerAuth } from '@nestjs/swagger';
import { SimulatorService } from './simulator.service';
import { JwtAuthGuard } from '../auth/guards/auth.guards';

@ApiTags('Simulation')
@Controller('simulator')
@UseGuards(JwtAuthGuard)
@ApiBearerAuth()
export class SimulatorController {
    constructor(private readonly simulatorService: SimulatorService) { }

    @Get()
    @ApiOperation({ summary: 'Get tactical simulator status' })
    @ApiResponse({ status: 200, description: 'Simulator status retrieved successfully' })
    async getStatus() {
        return this.simulatorService.getStatus();
    }

    @Post('scenarios')
    @ApiOperation({ summary: 'Create a new tactical scenario' })
    async createScenario(@Body() data: any) {
        return this.simulatorService.createScenario(data);
    }

    @Get('scenarios')
    @ApiOperation({ summary: 'List all tactical scenarios' })
    async listScenarios() {
        return this.simulatorService.listScenarios();
    }

    @Post('simulate')
    @ApiOperation({ summary: 'Simulate a match based on a scenario' })
    async simulateMatch(@Body() data: any) {
        return this.simulatorService.simulateMatch(data);
    }

    @Post('run')
    @ApiOperation({ summary: 'Run a tactical "What-If" simulation' })
    @ApiResponse({ status: 200, description: 'Simulation completed' })
    async runSimulation(@Body() data: any) {
        return this.simulatorService.runSimulation(data);
    }

    @Get('results/:simulationId')
    @ApiOperation({ summary: 'Get simulation results' })
    async getResults(@Param('simulationId') simulationId: string) {
        return this.simulatorService.getResults(simulationId);
    }
}
