import { BadRequestException, Injectable, Logger, NotFoundException, ForbiddenException } from '@nestjs/common';

import { randomUUID } from 'crypto';

import { Prisma } from '@prisma/client';

import { PythonClientService } from '../../shared/integrations/python-client/python-client.service';
import { throwMappedPythonError } from '../../shared/integrations/python-client/python-error';

import { PrismaService } from '../../common/prisma/prisma.service';



type MatchContext = Record<string, unknown>;



type TacticalAdvice = {

  advice_id: string;

  match_id: string;

  priority: 'critical' | 'high' | 'medium' | 'low';

  title: string;

  description: string;

  confidence: number;

  reasoning: string;

  implementation_difficulty: 'easy' | 'medium' | 'hard';

  expected_impact: number;

  timing: 'immediate' | 'next_break' | 'half_time' | 'next_match';

  created_at: string;

  expires_at?: string;

};



type AdviceSession = {

  session_id: string;

  match_id: string;

  user_id?: string;

  initial_context: MatchContext;

  current_context: MatchContext;

  active_advice: TacticalAdvice[];

  advice_history: TacticalAdvice[];

  session_start: string;

  last_update: string;

  status: 'active' | 'paused' | 'ended';

};



@Injectable()

export class SimulatorService {

  private readonly logger = new Logger(SimulatorService.name);



  constructor(

    private readonly python: PythonClientService,

    private readonly prisma: PrismaService,

  ) {}



  async getStatus() {

    this.logger.log('Fetching simulator status from Python API');

    return this.python.getSafe('/simulator/', {

      status: 'error',

      message: 'Could not connect to simulator engine',

    });

  }



  private engine<T>(op: () => Promise<T>): Promise<T> {
    return op().catch((error: unknown) => throwMappedPythonError(error, 'Simulator'));
  }

  private requireId(value: string, name: string): string {
    const id = (value ?? '').trim();
    if (!id || id.length > 128 || /[\s/\\]/.test(id)) {
      throw new BadRequestException(`${name} is required`);
    }
    return id;
  }

  createScenario(data: unknown) {
    if (data == null || typeof data !== 'object' || Array.isArray(data)) {
      throw new BadRequestException('Scenario body must be an object');
    }
    return this.engine(() => this.python.post('/simulator/scenarios', data));
  }

  listScenarios() {
    return this.python.getSafe('/simulator/scenarios', { scenarios: [] });
  }

  getScenario(scenarioId: string) {
    const id = this.requireId(scenarioId, 'scenarioId');
    return this.engine(() => this.python.get(`/simulator/scenarios/${id}`));
  }

  updateScenario(scenarioId: string, updates: unknown) {
    const id = this.requireId(scenarioId, 'scenarioId');
    if (updates == null || typeof updates !== 'object' || Array.isArray(updates)) {
      throw new BadRequestException('Scenario update must be an object');
    }
    return this.engine(() => this.python.put(`/simulator/scenarios/${id}`, updates));
  }

  deleteScenario(scenarioId: string) {
    const id = this.requireId(scenarioId, 'scenarioId');
    return this.engine(() => this.python.delete(`/simulator/scenarios/${id}`));
  }

  simulateMatch(data: unknown) {
    if (data == null || typeof data !== 'object' || Array.isArray(data)) {
      throw new BadRequestException('Simulation body must be an object');
    }
    return this.engine(() => this.python.post('/simulator/simulate', data));
  }

  runSimulation(data: unknown) {
    if (data == null || typeof data !== 'object' || Array.isArray(data)) {
      throw new BadRequestException('Simulation body must be an object');
    }
    this.logger.log('Running simulation via Python API');
    return this.engine(() => this.python.post('/simulator/run', data));
  }

  getResults(simulationId: string) {
    const id = this.requireId(simulationId, 'simulationId');
    return this.engine(() => this.python.get(`/simulator/results/${id}`));
  }

  whatIf(data: unknown) {
    if (data == null || typeof data !== 'object' || Array.isArray(data)) {
      throw new BadRequestException('What-if body must be an object');
    }
    return this.engine(() => this.python.post('/simulator/what-if', data));
  }

  getWhatIf(analysisId: string) {
    const id = this.requireId(analysisId, 'analysisId');
    return this.engine(() => this.python.get(`/simulator/what-if/${id}`));
  }

  listTemplates() {
    return this.python.getSafe('/simulator/templates', { templates: [] });
  }

  getTemplate(templateId: string) {
    const id = this.requireId(templateId, 'templateId');
    return this.engine(() => this.python.get(`/simulator/templates/${id}`));
  }

  compare(data: unknown) {
    if (data == null || typeof data !== 'object' || Array.isArray(data)) {
      throw new BadRequestException('Comparison body must be an object');
    }
    return this.engine(() => this.python.post('/simulator/compare', data));
  }

  getComparison(comparisonId: string) {
    const id = this.requireId(comparisonId, 'comparisonId');
    return this.engine(() => this.python.get(`/simulator/compare/${id}`));
  }



  private buildAdviceFromContext(matchId: string, context: MatchContext): TacticalAdvice[] {

    const scoreHome = Number(context.score_home ?? context.home_score ?? 0);

    const scoreAway = Number(context.score_away ?? context.away_score ?? 0);

    const minute = Number(context.minute ?? context.match_minute ?? 45);

    const pressing = Number(context.press_intensity ?? context.pressing_intensity ?? 0.5);

    const lineHeight = Number(context.defensive_line_height ?? context.line_height ?? 0.5);

    const trailing = scoreHome < scoreAway;

    const leading = scoreHome > scoreAway;



    const items: Omit<TacticalAdvice, 'advice_id' | 'match_id' | 'created_at'>[] = [];



    if (trailing && minute >= 60) {

      items.push({

        priority: 'high',

        title: 'Increase attacking width',

        description: 'Stretch the opposition block with wing play and overlapping full-backs.',

        confidence: 0.78,

        reasoning: 'Trailing after 60 minutes — horizontal stretch creates crossing and cut-back chances.',

        implementation_difficulty: 'medium',

        expected_impact: 0.72,

        timing: 'immediate',

      });

    }



    if (lineHeight > 0.65) {

      items.push({

        priority: 'medium',

        title: 'Drop defensive line 5–8 metres',

        description: 'Reduce space in behind against pacey forwards.',

        confidence: 0.81,

        reasoning: 'High line height increases transition vulnerability.',

        implementation_difficulty: 'easy',

        expected_impact: 0.55,

        timing: minute >= 45 ? 'next_break' : 'immediate',

      });

    }



    if (pressing < 0.35) {

      items.push({

        priority: 'medium',

        title: 'Trigger coordinated press in wide zones',

        description: 'Step press when ball is forced to predictable wide areas.',

        confidence: 0.7,

        reasoning: 'Low press intensity allows opponent rhythm in midfield.',

        implementation_difficulty: 'medium',

        expected_impact: 0.48,

        timing: 'next_break',

      });

    }



    if (leading && minute >= 75) {

      items.push({

        priority: 'high',

        title: 'Protect lead with compact mid-block',

        description: 'Narrow shape, delay attacks, force low-xG shots from distance.',

        confidence: 0.84,

        reasoning: 'Late-game lead — compactness limits clear chances.',

        implementation_difficulty: 'easy',

        expected_impact: 0.67,

        timing: 'immediate',

      });

    }



    if (items.length === 0) {

      items.push({

        priority: 'low',

        title: 'Maintain current tactical balance',

        description: 'No critical adjustments detected from current match context.',

        confidence: 0.62,

        reasoning: 'Context metrics are within balanced ranges.',

        implementation_difficulty: 'easy',

        expected_impact: 0.2,

        timing: 'next_break',

      });

    }



    const now = new Date().toISOString();

    return items.map((item) => ({

      ...item,

      advice_id: randomUUID(),

      match_id: matchId,

      created_at: now,

      expires_at: new Date(Date.now() + 15 * 60 * 1000).toISOString(),

    }));

  }



  async requestAdvice(body: { match_id?: string; context?: MatchContext }) {

    const matchId = body.match_id ?? randomUUID();

    const context = body.context ?? {};

    const advice = await this.generateAdvice(matchId, context);

    return { match_id: matchId, advice };

  }



  async generateAdvice(matchId: string, context: MatchContext) {

    try {

      const sim = (await this.python.post('/simulator/what-if', {

        baseline: context,

        changes: context,

      })) as { recommendations?: string[]; summary?: string };

      const pythonRecs = sim?.recommendations ?? [];

      if (pythonRecs.length > 0) {

        const now = new Date().toISOString();

        return pythonRecs.map((text, idx) => ({

          advice_id: randomUUID(),

          match_id: matchId,

          priority: (idx === 0 ? 'high' : 'medium') as TacticalAdvice['priority'],

          title: text.split(';')[0].slice(0, 80) || 'Tactical adjustment',

          description: text,

          confidence: 0.75,

          reasoning: sim.summary ?? 'Derived from Python tactical simulation engine.',

          implementation_difficulty: 'medium' as const,

          expected_impact: 0.6,

          timing: 'immediate' as const,

          created_at: now,

        }));

      }

    } catch {

      this.logger.warn('Python advice unavailable — using local tactical stub');

    }

    return this.buildAdviceFromContext(matchId, context);

  }



  private toSession(row: {

    sessionId: string;

    matchId: string;

    userId: string | null;

    initialContext: unknown;

    currentContext: unknown;

    activeAdvice: unknown;

    adviceHistory: unknown;

    sessionStart: Date;

    lastUpdate: Date;

    status: string;

  }): AdviceSession {

    return {

      session_id: row.sessionId,

      match_id: row.matchId,

      user_id: row.userId ?? undefined,

      initial_context: (row.initialContext ?? {}) as MatchContext,

      current_context: (row.currentContext ?? {}) as MatchContext,

      active_advice: (row.activeAdvice ?? []) as TacticalAdvice[],

      advice_history: (row.adviceHistory ?? []) as TacticalAdvice[],

      session_start: row.sessionStart.toISOString(),

      last_update: row.lastUpdate.toISOString(),

      status: row.status as AdviceSession['status'],

    };

  }



  private async persistSession(session: AdviceSession) {

    await this.prisma.adviceSession.upsert({

      where: { matchId: session.match_id },

      create: {

        sessionId: session.session_id,

        matchId: session.match_id,

        userId: session.user_id ?? null,

        initialContext: session.initial_context as Prisma.InputJsonValue,

        currentContext: session.current_context as Prisma.InputJsonValue,

        activeAdvice: session.active_advice as Prisma.InputJsonValue,

        adviceHistory: session.advice_history as Prisma.InputJsonValue,

        sessionStart: new Date(session.session_start),

        lastUpdate: new Date(session.last_update),

        status: session.status,

      },

      update: {

        currentContext: session.current_context as Prisma.InputJsonValue,

        activeAdvice: session.active_advice as Prisma.InputJsonValue,

        adviceHistory: session.advice_history as Prisma.InputJsonValue,

        lastUpdate: new Date(session.last_update),

        status: session.status,

      },

    });

  }



  async startAdviceSession(

    matchId: string,

    initialContext: MatchContext,

    userId?: string,

  ): Promise<AdviceSession> {

    const advice = this.buildAdviceFromContext(matchId, initialContext);

    const now = new Date().toISOString();

    const session: AdviceSession = {

      session_id: randomUUID(),

      match_id: matchId,

      user_id: userId,

      initial_context: initialContext,

      current_context: initialContext,

      active_advice: advice,

      advice_history: [...advice],

      session_start: now,

      last_update: now,

      status: 'active',

    };

    await this.persistSession(session);

    return session;

  }



  async getAdviceSession(matchId: string, userId?: string): Promise<AdviceSession> {

    const row = await this.prisma.adviceSession.findUnique({

      where: { matchId },

    });



    if (!row || row.status === 'ended') {

      throw new NotFoundException(`Advice session not found for match ${matchId}`);

    }



    if (!userId || !row.userId || row.userId !== userId) {

      throw new ForbiddenException('Not authorized to access this advice session');

    }



    return this.toSession(row);

  }



  async updateAdviceSession(

    matchId: string,

    context: Partial<MatchContext>,

    userId?: string,

  ): Promise<AdviceSession> {

    const session = await this.getAdviceSession(matchId, userId);

    session.current_context = { ...session.current_context, ...context };

    const newAdvice = await this.generateAdvice(matchId, session.current_context);

    session.active_advice = newAdvice;

    session.advice_history.push(...newAdvice);

    session.last_update = new Date().toISOString();

    await this.persistSession(session);

    return session;

  }



  async endAdviceSession(matchId: string, userId?: string) {

    const row = await this.prisma.adviceSession.findUnique({

      where: { matchId },

    });



    if (!row) {

      throw new NotFoundException(`Advice session not found for match ${matchId}`);

    }



    if (!userId || !row.userId || row.userId !== userId) {

      throw new ForbiddenException('Not authorized to end this advice session');

    }



    await this.prisma.adviceSession.update({

      where: { matchId },

      data: {

        status: 'ended',

        lastUpdate: new Date(),

      },

    });



    return { message: 'Advice session ended', match_id: matchId };

  }



  async listAdviceSessions(userId?: string, limit = 20) {

    if (!userId) {

      throw new ForbiddenException('Not authorized to list advice sessions');

    }

    const take = Math.min(Math.max(limit, 1), 50);

    const where = { userId };



    const [rows, total] = await Promise.all([

      this.prisma.adviceSession.findMany({

        where,

        orderBy: { lastUpdate: 'desc' },

        take,

      }),

      this.prisma.adviceSession.count({ where }),

    ]);



    const sessions = rows.map((row) => {

      const session = this.toSession(row);

      return {

        session_id: session.session_id,

        match_id: session.match_id,

        status: session.status,

        session_start: session.session_start,

        last_update: session.last_update,

        active_advice_count: session.active_advice.length,

        context_summary: {

          score_home: session.current_context.score_home ?? session.current_context.home_score,

          score_away: session.current_context.score_away ?? session.current_context.away_score,

          minute: session.current_context.minute ?? session.current_context.match_minute,

        },

      };

    });



    return { sessions, total };

  }

}


