import { Injectable, Logger } from '@nestjs/common';
import { existsSync, readFileSync } from 'fs';
import { resolve } from 'path';
import { GROUNDING_SNAPSHOT } from './grounding.snapshot';
import {
  attachPayload,
  templateAnswer,
  unsupportedNumbers,
  type AssistantMatchInput,
  type AssistantTag,
  type Citation,
  type GroundingContext,
  type MetricBlock,
} from './grounded';

export interface AssistantAskResult {
  mode: 'template' | 'model' | 'template-fallback';
  answer: string;
  citations: Citation[];
  note: string;
}

interface MetricLike {
  n?: unknown;
  log_loss?: unknown;
  brier?: unknown;
  rps?: unknown;
  accuracy?: unknown;
}

function readJson(file: string): unknown | null {
  try {
    if (!existsSync(file)) return null;
    return JSON.parse(readFileSync(file, 'utf8')) as unknown;
  } catch {
    return null;
  }
}

function asMetric(raw: unknown): MetricBlock | null {
  if (!raw || typeof raw !== 'object') return null;
  const row = raw as MetricLike;
  const keys = ['n', 'log_loss', 'brier', 'rps', 'accuracy'] as const;
  const out = {} as MetricBlock;
  for (const key of keys) {
    const value = row[key];
    if (typeof value !== 'number' || !Number.isFinite(value)) return null;
    out[key] = value;
  }
  return out;
}

function fromFiles(root: string): GroundingContext | null {
  const index = readJson(resolve(root, 'models/index.json')) as {
    source?: unknown;
    generated?: unknown;
    leagues?: unknown;
  } | null;
  if (!index || !Array.isArray(index.leagues)) return null;
  const leagues = [];
  for (const row of index.leagues) {
    if (!row || typeof row !== 'object') continue;
    const league = row as {
      code?: unknown;
      name?: unknown;
      data_through?: unknown;
      backtest?: { model?: unknown; base?: unknown; market?: unknown };
    };
    const model = asMetric(league.backtest?.model);
    const base = asMetric(league.backtest?.base);
    const market = asMetric(league.backtest?.market);
    if (typeof league.code !== 'string' || typeof league.name !== 'string' || !model || !base || !market) continue;
    leagues.push({
      code: league.code,
      name: league.name,
      data_through: typeof league.data_through === 'string' ? league.data_through : undefined,
      model,
      base,
      market,
    });
  }
  if (!leagues.length) return null;

  const sb = readJson(resolve(root, 'models/backtest-statsbomb.json')) as {
    test_set?: unknown;
    matches?: unknown;
    refit_days?: unknown;
    metrics?: Record<string, unknown>;
  } | null;
  const sbMetrics: Record<string, MetricBlock> = {};
  if (sb?.metrics && typeof sb.metrics === 'object') {
    for (const [key, value] of Object.entries(sb.metrics)) {
      const metric = asMetric(value);
      if (metric) sbMetrics[key] = metric;
    }
  }

  const multi = readJson(resolve(root, 'models/backtest-multiseason.json')) as {
    test_set?: unknown;
    matches?: unknown;
    refit_days?: unknown;
    min_matches?: unknown;
    adopted?: unknown;
    wins_both?: Record<string, unknown>;
  } | null;
  const wins: Record<string, number> = {};
  if (multi?.wins_both && typeof multi.wins_both === 'object') {
    for (const [key, value] of Object.entries(multi.wins_both)) {
      if (typeof value === 'number' && Number.isFinite(value)) wins[key] = value;
    }
  }

  const competitions = readJson(resolve(root, 'statsbomb/competitions.json')) as {
    source?: unknown;
    competitions?: unknown;
  } | null;
  const rows = Array.isArray(competitions?.competitions) ? competitions.competitions : [];
  const aggregate = rows
    .filter((row): row is { key: string; label: string; aggregate?: boolean } => {
      if (!row || typeof row !== 'object') return false;
      const item = row as { key?: unknown; label?: unknown; aggregate?: unknown };
      return item.aggregate === true && typeof item.key === 'string' && typeof item.label === 'string';
    })
    .map((row) => ({ key: row.key, label: row.label }));

  return {
    backtest_source: typeof index.source === 'string' ? index.source : undefined,
    backtest_generated: typeof index.generated === 'string' ? index.generated : undefined,
    leagues,
    statsbomb_backtest: Object.keys(sbMetrics).length
      ? {
          test_set: typeof sb?.test_set === 'string' ? sb.test_set : undefined,
          matches: typeof sb?.matches === 'number' ? sb.matches : undefined,
          refit_days: typeof sb?.refit_days === 'number' ? sb.refit_days : undefined,
          metrics: sbMetrics,
        }
      : undefined,
    multiseason: multi
      ? {
          test_set: typeof multi.test_set === 'string' ? multi.test_set : undefined,
          matches: typeof multi.matches === 'number' ? multi.matches : undefined,
          refit_days: typeof multi.refit_days === 'number' ? multi.refit_days : undefined,
          min_matches: typeof multi.min_matches === 'number' ? multi.min_matches : undefined,
          adopted: typeof multi.adopted === 'string' ? multi.adopted : undefined,
          wins_both: Object.keys(wins).length ? wins : undefined,
        }
      : undefined,
    catalogue: rows.length
      ? {
          source: typeof competitions?.source === 'string' ? competitions.source : undefined,
          total: rows.length,
          aggregate,
        }
      : undefined,
  };
}

function dataRoots(): string[] {
  const env = process.env.PITCHSIDE_PUBLIC_DATA;
  return [
    env,
    resolve(process.cwd(), '../../../../football-analysis-frontend/public/data'),
    resolve(process.cwd(), '../../../football-analysis-frontend/public/data'),
  ].filter((root): root is string => Boolean(root));
}

export function loadGrounding(): GroundingContext {
  for (const root of dataRoots()) {
    const loaded = fromFiles(root);
    if (loaded) return loaded;
  }
  return GROUNDING_SNAPSHOT;
}

function promptContext(ctx: GroundingContext): GroundingContext {
  if (!ctx.catalogue) return ctx;
  return {
    ...ctx,
    catalogue: {
      ...ctx.catalogue,
      aggregate_count: ctx.catalogue.aggregate.length,
    } as GroundingContext['catalogue'] & { aggregate_count: number },
  };
}

@Injectable()
export class AssistantService {
  private readonly logger = new Logger(AssistantService.name);
  private cached: GroundingContext | null = null;

  grounding(): GroundingContext {
    if (!this.cached) this.cached = loadGrounding();
    return this.cached;
  }

  async ask(question: string, tags?: AssistantTag[] | null, match?: AssistantMatchInput | null): Promise<AssistantAskResult> {
    const ctx = attachPayload(this.grounding(), tags, match);
    const blob = JSON.stringify(promptContext(ctx));
    const key = process.env.OPENAI_API_KEY || process.env.ASSISTANT_API_KEY;
    if (key) {
      try {
        const modeled = await this.callModel(key, question, blob);
        const bad = [
          ...unsupportedNumbers(modeled.answer, blob),
          ...modeled.citations.flatMap((c) => unsupportedNumbers(String(c.value ?? ''), blob)),
        ];
        if (!bad.length && modeled.answer.trim()) {
          return {
            mode: 'model',
            answer: modeled.answer.trim(),
            citations: modeled.citations,
            note: 'Model answer. Every number was checked against the context payload.',
          };
        }
        this.logger.warn(`Assistant model cited numbers not in context: ${bad.join(', ')}`);
        return this.template(question, ctx, blob, 'template-fallback', 'The model cited a number that is not in the context, so this is the template answer.');
      } catch (error) {
        const message = error instanceof Error ? error.message : 'model request failed';
        this.logger.warn(`Assistant model unavailable: ${message}`);
      }
    }
    const note = key
      ? 'The model request failed, so this is the template answer over loaded files and your payload.'
      : 'No OPENAI_API_KEY is configured. This is a template answer over the loaded backtest, StatsBomb catalogue, and any tags or match stats in the request.';
    return this.template(question, ctx, blob, 'template', note);
  }

  private template(
    question: string,
    ctx: GroundingContext,
    blob: string,
    mode: 'template' | 'template-fallback',
    note: string,
  ): AssistantAskResult {
    const drafted = templateAnswer(question, ctx);
    const bad = unsupportedNumbers(drafted.answer, blob);
    if (bad.length) {
      this.logger.error(`Template cited numbers missing from context: ${bad.join(', ')}`);
      return {
        mode,
        answer: 'The answer was withheld because it would have included a number that is not in the loaded context.',
        citations: [],
        note,
      };
    }
    return { mode, answer: drafted.answer, citations: drafted.citations, note };
  }

  private async callModel(key: string, question: string, blob: string): Promise<{ answer: string; citations: Citation[] }> {
    const model = process.env.OPENAI_MODEL || 'gpt-4o-mini';
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 12000);
    try {
      const response = await fetch('https://api.openai.com/v1/chat/completions', {
        method: 'POST',
        signal: controller.signal,
        headers: {
          Authorization: `Bearer ${key}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          model,
          temperature: 0,
          response_format: { type: 'json_object' },
          messages: [
            {
              role: 'system',
              content:
                'You are a football analyst. Use only names and numbers that appear verbatim in CONTEXT. Return JSON {"answer": string, "citations": [{"source": string, "field": string, "value": string}]}. Do not round, multiply, or invent a statistic. If CONTEXT cannot answer, say so and use an empty citations array.',
            },
            { role: 'user', content: `CONTEXT:\n${blob}\n\nQUESTION:\n${question}` },
          ],
        }),
      });
      if (!response.ok) {
        throw new Error(`OpenAI HTTP ${response.status}`);
      }
      const body = (await response.json()) as {
        choices?: { message?: { content?: string } }[];
      };
      const content = body.choices?.[0]?.message?.content;
      if (!content) throw new Error('OpenAI returned an empty message');
      const parsed = JSON.parse(content) as { answer?: unknown; citations?: Citation[] };
      return {
        answer: typeof parsed.answer === 'string' ? parsed.answer : '',
        citations: Array.isArray(parsed.citations) ? parsed.citations.slice(0, 24) : [],
      };
    } finally {
      clearTimeout(timer);
    }
  }
}
