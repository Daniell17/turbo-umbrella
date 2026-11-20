/** Rule-based answers that may only repeat numbers present in the context object. */

export interface MetricBlock {
  n: number;
  log_loss: number;
  brier: number;
  rps: number;
  accuracy: number;
}

export interface LeagueGrounding {
  code: string;
  name: string;
  data_through?: string;
  model: MetricBlock;
  base: MetricBlock;
  market: MetricBlock;
}

export interface GroundingContext {
  backtest_source?: string;
  backtest_generated?: string;
  leagues: LeagueGrounding[];
  statsbomb_backtest?: {
    test_set?: string;
    matches?: number;
    refit_days?: number;
    metrics: Record<string, MetricBlock>;
  };
  multiseason?: {
    test_set?: string;
    matches?: number;
    refit_days?: number;
    min_matches?: number;
    adopted?: string;
    wins_both?: Record<string, number>;
  };
  catalogue?: {
    source?: string;
    total: number;
    aggregate: { key: string; label: string }[];
  };
  tags?: { total: number; by_type: Record<string, number> };
  match?: { home?: string; away?: string; label?: string; stats: Record<string, number> };
}

export interface Citation {
  source: string;
  field: string;
  value: string;
}

export interface AssistantTag {
  type?: string;
  team?: string;
}

export interface AssistantMatchInput {
  home?: string;
  away?: string;
  label?: string;
  stats?: Record<string, unknown>;
}

const NUMBER_RE = /-?\d+(?:\.\d+)?/g;

export function numbersIn(text: string): string[] {
  return text.match(NUMBER_RE) ?? [];
}

/** Numbers in `answer` that do not appear verbatim in `contextBlob`. */
export function unsupportedNumbers(answer: string, contextBlob: string): string[] {
  const allowed = new Set(numbersIn(contextBlob));
  return numbersIn(answer).filter((n) => !allowed.has(n));
}

function num(value: number): string {
  return JSON.stringify(value);
}

export function attachPayload(
  base: GroundingContext,
  tags?: AssistantTag[] | null,
  match?: AssistantMatchInput | null,
): GroundingContext {
  const ctx: GroundingContext = {
    ...base,
    leagues: base.leagues,
  };
  if (Array.isArray(tags) && tags.length) {
    const by_type: Record<string, number> = {};
    for (const tag of tags) {
      const key = typeof tag?.type === 'string' && tag.type.trim() ? tag.type.trim() : 'unknown';
      by_type[key] = (by_type[key] ?? 0) + 1;
    }
    ctx.tags = { total: tags.length, by_type };
  }
  if (match && typeof match === 'object') {
    const stats: Record<string, number> = {};
    const raw = match.stats && typeof match.stats === 'object' ? match.stats : {};
    for (const [key, value] of Object.entries(raw)) {
      if (typeof value === 'number' && Number.isFinite(value)) stats[key] = value;
    }
    if (Object.keys(stats).length || match.home || match.away) {
      ctx.match = {
        home: typeof match.home === 'string' ? match.home.slice(0, 120) : undefined,
        away: typeof match.away === 'string' ? match.away.slice(0, 120) : undefined,
        label: typeof match.label === 'string' ? match.label.slice(0, 160) : undefined,
        stats,
      };
    }
  }
  return ctx;
}

export function templateAnswer(
  question: string,
  ctx: GroundingContext,
): { answer: string; citations: Citation[] } {
  const q = question.toLowerCase();
  const citations: Citation[] = [];
  const lines: string[] = [];
  const cite = (source: string, field: string, value: number) => {
    const printed = num(value);
    citations.push({ source, field, value: printed });
    return printed;
  };

  const league = ctx.leagues.find(
    (l) => q.includes(l.name.toLowerCase()) || q.includes(l.code.toLowerCase()),
  );
  const wantsBacktest = /backtest|predict|accuracy|brier|log loss|log-loss|dixon|market|base rate/.test(q);
  const wantsOpen = /statsbomb|open data|competition|catalogue|catalog|world cup|euro/.test(q);
  const wantsTags = Boolean(ctx.tags) && /tag|event|press|shot|pass|dribble|tackle|turnover|foul|intercept/.test(q);
  const wantsMatch = Boolean(ctx.match && Object.keys(ctx.match.stats).length) && /match|xg|possession|ppda|shot|press|home|away/.test(q);
  const wantsMulti = Boolean(ctx.multiseason) && /multi-season|multiseason|blend|wins both/.test(q);
  const wantsSb = Boolean(ctx.statsbomb_backtest?.metrics?.current) && /statsbomb|open data|premier league 2015/.test(q);

  if (league && (wantsBacktest || q.includes(league.name.toLowerCase()))) {
    const acc = cite(`backtest:${league.code}`, 'model.accuracy', league.model.accuracy);
    const n = cite(`backtest:${league.code}`, 'model.n', league.model.n);
    const base = cite(`backtest:${league.code}`, 'base.accuracy', league.base.accuracy);
    const market = cite(`backtest:${league.code}`, 'market.accuracy', league.market.accuracy);
    const ll = cite(`backtest:${league.code}`, 'model.log_loss', league.model.log_loss);
    const brier = cite(`backtest:${league.code}`, 'model.brier', league.model.brier);
    const through = league.data_through ? ` Data through ${league.data_through}.` : '';
    lines.push(
      `${league.name} (${league.code}) model accuracy is ${acc} on n=${n}.${through} Base-rate accuracy is ${base}. Market accuracy is ${market}. Model log loss is ${ll}. Model Brier is ${brier}.`,
    );
  } else if (wantsBacktest && ctx.leagues.length) {
    lines.push('Loaded public backtest, model accuracy and sample size:');
    for (const l of ctx.leagues) {
      const acc = cite(`backtest:${l.code}`, 'model.accuracy', l.model.accuracy);
      const n = cite(`backtest:${l.code}`, 'model.n', l.model.n);
      lines.push(`${l.name} (${l.code}) model accuracy ${acc}, n=${n}.`);
    }
  }

  if (wantsSb && ctx.statsbomb_backtest?.metrics?.current) {
    const block = ctx.statsbomb_backtest.metrics.current;
    const n = cite('backtest-statsbomb', 'metrics.current.n', block.n);
    const acc = cite('backtest-statsbomb', 'metrics.current.accuracy', block.accuracy);
    const ll = cite('backtest-statsbomb', 'metrics.current.log_loss', block.log_loss);
    const brier = cite('backtest-statsbomb', 'metrics.current.brier', block.brier);
    const label = ctx.statsbomb_backtest.test_set ? `${ctx.statsbomb_backtest.test_set}: ` : '';
    lines.push(`${label}current model n=${n}, accuracy ${acc}, log loss ${ll}, Brier ${brier}.`);
  }

  if (wantsMulti && ctx.multiseason) {
    const ms = ctx.multiseason;
    const bits: string[] = [];
    if (typeof ms.matches === 'number') bits.push(`matches ${cite('backtest-multiseason', 'matches', ms.matches)}`);
    if (typeof ms.wins_both?.blend === 'number') {
      bits.push(`blend wins_both ${cite('backtest-multiseason', 'wins_both.blend', ms.wins_both.blend)}`);
    }
    if (typeof ms.wins_both?.elo === 'number') {
      bits.push(`elo wins_both ${cite('backtest-multiseason', 'wins_both.elo', ms.wins_both.elo)}`);
    }
    if (bits.length) {
      lines.push(`Multi-season file (${ms.adopted ? `adopted ${ms.adopted}` : 'loaded'}): ${bits.join(', ')}.`);
    }
  }

  if (wantsOpen && ctx.catalogue) {
    const total = cite('statsbomb-catalogue', 'total', ctx.catalogue.total);
    const agg = cite('statsbomb-catalogue', 'aggregate_count', ctx.catalogue.aggregate.length);
    const labels = ctx.catalogue.aggregate.map((c) => c.label).join(', ');
    lines.push(
      `The StatsBomb catalogue lists ${total} competitions. ${agg} are marked aggregate and shipped as event-data summaries: ${labels}.`,
    );
  }

  if (wantsTags && ctx.tags) {
    const total = cite('session-tags', 'total', ctx.tags.total);
    const bits = Object.entries(ctx.tags.by_type).map(
      ([key, count]) => `${key} ${cite('session-tags', `by_type.${key}`, count)}`,
    );
    lines.push(`Attached tags: ${total} events (${bits.join(', ')}).`);
  }

  if (wantsMatch && ctx.match) {
    const bits = Object.entries(ctx.match.stats).map(
      ([key, value]) => `${key} ${cite('match-payload', key, value)}`,
    );
    const who = [ctx.match.home, ctx.match.away].filter(Boolean).join(' vs ');
    lines.push(who ? `Match payload ${who}: ${bits.join(', ')}.` : `Match payload: ${bits.join(', ')}.`);
  }

  if (!lines.length) {
    return {
      answer:
        'Nothing in the loaded backtest, StatsBomb catalogue, attached tags, or match payload answers that. Ask about a league backtest, the open-data catalogue, or attach tags from Studio.',
      citations: [],
    };
  }
  return { answer: lines.join(' '), citations };
}
