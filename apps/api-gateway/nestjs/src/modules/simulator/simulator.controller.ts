import {
  Controller,
  Get,
  Post,
  Put,
  Delete,
  Body,
  Param,
  Query,
  UseGuards,
  Request,
  BadRequestException,
} from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiBearerAuth } from '@nestjs/swagger';
import { SimulatorService } from './simulator.service';
import { SimulatorAuthGuard } from '../auth/guards/auth.guards';
import { parseOptionalInt } from '../../common/utils/parse-optional-int';

@ApiTags('Simulation')
@Controller('intelligence/simulator')
@UseGuards(SimulatorAuthGuard)
@ApiBearerAuth()
export class SimulatorController {
  constructor(private readonly simulatorService: SimulatorService) {}

  @Get()
  @ApiOperation({ summary: 'Get tactical simulator status' })
  @ApiResponse({ status: 200, description: 'Simulator status retrieved successfully' })
  async getStatus() {
    return this.simulatorService.getStatus();
  }

  @Post('scenarios')
  @ApiOperation({ summary: 'Create a new tactical scenario' })
  async createScenario(@Body() data: unknown) {
    return this.simulatorService.createScenario(data);
  }

  @Get('scenarios')
  @ApiOperation({ summary: 'List all tactical scenarios' })
  async listScenarios() {
    return this.simulatorService.listScenarios();
  }

  @Get('scenarios/:scenarioId')
  @ApiOperation({ summary: 'Get a tactical scenario by ID' })
  async getScenario(@Param('scenarioId') scenarioId: string) {
    return this.simulatorService.getScenario(scenarioId);
  }

  @Put('scenarios/:scenarioId')
  @ApiOperation({ summary: 'Update a tactical scenario' })
  async updateScenario(@Param('scenarioId') scenarioId: string, @Body() updates: unknown) {
    return this.simulatorService.updateScenario(scenarioId, updates);
  }

  @Delete('scenarios/:scenarioId')
  @ApiOperation({ summary: 'Delete a tactical scenario' })
  async deleteScenario(@Param('scenarioId') scenarioId: string) {
    return this.simulatorService.deleteScenario(scenarioId);
  }

  @Post('simulate')
  @ApiOperation({ summary: 'Simulate a match based on a scenario' })
  async simulateMatch(@Body() data: unknown) {
    return this.simulatorService.simulateMatch(data);
  }

  @Post('run')
  @ApiOperation({ summary: 'Run a tactical "What-If" simulation' })
  @ApiResponse({ status: 200, description: 'Simulation completed' })
  async runSimulation(@Body() data: unknown) {
    return this.simulatorService.runSimulation(data);
  }

  @Get('results/:simulationId')
  @ApiOperation({ summary: 'Get simulation results' })
  async getResults(@Param('simulationId') simulationId: string) {
    return this.simulatorService.getResults(simulationId);
  }

  @Post('what-if')
  @ApiOperation({ summary: 'Run what-if tactical analysis' })
  @ApiResponse({ status: 200, description: 'What-if comparison completed' })
  async whatIf(@Body() data: unknown) {
    return this.simulatorService.whatIf(data);
  }

  @Get('what-if/:analysisId')
  @ApiOperation({ summary: 'Get what-if analysis result' })
  async getWhatIf(@Param('analysisId') analysisId: string) {
    return this.simulatorService.getWhatIf(analysisId);
  }

  @Post('advice')
  @ApiOperation({ summary: 'Request tactical advice for match context (stateless)' })
  async requestAdvice(@Body() body: { match_id?: string; context?: Record<string, unknown> }) {
    return this.simulatorService.requestAdvice(body);
  }

  @Post('advice/start')
  @ApiOperation({ summary: 'Start real-time tactical advice session' })
  async startAdvice(
    @Body()
    body: {
      match_id?: string;
      matchId?: string;
      context?: Record<string, unknown>;
    },
    @Request() req,
  ) {
    const matchId = (body.match_id || body.matchId || '').trim();
    if (!matchId) {
      throw new BadRequestException('match_id is required');
    }
    return this.simulatorService.startAdviceSession(
      matchId,
      body.context ?? {},
      req.user?.id,
    );
  }

  @Get('advice/sessions')
  @ApiOperation({ summary: 'List recent tactical advice sessions for UI history' })
  async listAdviceSessions(
    @Request() req,
    @Query('limit') limitRaw?: string,
  ) {
    return this.simulatorService.listAdviceSessions(
      req.user?.id,
      parseOptionalInt(limitRaw, 20, { min: 1, max: 100 }),
    );
  }

  @Get('advice/:matchId')
  @ApiOperation({ summary: 'Get current tactical advice' })
  async getAdvice(@Param('matchId') matchId: string, @Request() req) {
    return this.simulatorService.getAdviceSession(matchId, req.user?.id);
  }

  @Put('advice/:matchId')
  @ApiOperation({ summary: 'Update match context for advice session' })
  async updateAdvice(
    @Param('matchId') matchId: string,
    @Body() body: { context?: Record<string, unknown> },
    @Request() req,
  ) {
    return this.simulatorService.updateAdviceSession(
      matchId,
      body.context ?? {},
      req.user?.id,
    );
  }

  @Delete('advice/:matchId')
  @ApiOperation({ summary: 'End tactical advice session' })
  async endAdvice(@Param('matchId') matchId: string, @Request() req) {
    return this.simulatorService.endAdviceSession(matchId, req.user?.id);
  }

  @Get('templates')
  @ApiOperation({ summary: 'List scenario templates' })
  async listTemplates() {
    return this.simulatorService.listTemplates();
  }

  @Get('templates/:templateId')
  @ApiOperation({ summary: 'Get scenario template' })
  async getTemplate(@Param('templateId') templateId: string) {
    return this.simulatorService.getTemplate(templateId);
  }

  @Post('compare')
  @ApiOperation({ summary: 'Compare multiple scenarios' })
  async compare(@Body() data: unknown) {
    return this.simulatorService.compare(data);
  }

  @Get('compare/:comparisonId')
  @ApiOperation({ summary: 'Get scenario comparison result' })
  async getComparison(@Param('comparisonId') comparisonId: string) {
    return this.simulatorService.getComparison(comparisonId);
  }
}
