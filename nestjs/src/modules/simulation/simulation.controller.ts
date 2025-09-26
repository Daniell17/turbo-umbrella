import { Controller, Post, Get, Param, Body } from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiParam, ApiBody } from '@nestjs/swagger';
import { SimulationService } from './simulation.service';

@ApiTags('Simulation')
@Controller('simulation')
export class SimulationController {
  constructor(private readonly simulationService: SimulationService) {}

  @Post('start')
  @ApiOperation({ summary: 'Start a tactical simulation' })
  @ApiBody({
    description: 'Simulation parameters',
    schema: {
      type: 'object',
      properties: {
        team1_id: { type: 'string' },
        team2_id: { type: 'string' },
        scenario: { type: 'string' },
        duration: { type: 'number' },
        parameters: { type: 'object' },
      },
      required: ['team1_id', 'team2_id'],
    },
  })
  @ApiResponse({
    status: 201,
    description: 'Simulation started successfully',
  })
  async startSimulation(@Body() simulationData: any) {
    return this.simulationService.startSimulation(simulationData);
  }

  @Get(':simulationId/status')
  @ApiOperation({ summary: 'Get simulation status' })
  @ApiParam({ name: 'simulationId', description: 'Simulation ID' })
  @ApiResponse({
    status: 200,
    description: 'Simulation status retrieved successfully',
  })
  async getSimulationStatus(@Param('simulationId') simulationId: string) {
    return this.simulationService.getSimulationStatus(simulationId);
  }

  @Get(':simulationId/results')
  @ApiOperation({ summary: 'Get simulation results' })
  @ApiParam({ name: 'simulationId', description: 'Simulation ID' })
  @ApiResponse({
    status: 200,
    description: 'Simulation results retrieved successfully',
  })
  async getSimulationResults(@Param('simulationId') simulationId: string) {
    return this.simulationService.getSimulationResults(simulationId);
  }
}
