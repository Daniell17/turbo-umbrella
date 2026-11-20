import { GROUNDING_SNAPSHOT } from '../../src/modules/assistant/grounding.snapshot';
import {
  attachPayload,
  templateAnswer,
  unsupportedNumbers,
  type GroundingContext,
} from '../../src/modules/assistant/grounded';
import { normalizeTagDataset } from '../../src/modules/datasets/dataset.normalize';

function blob(ctx: GroundingContext): string {
  const catalogue = ctx.catalogue
    ? { ...ctx.catalogue, aggregate_count: ctx.catalogue.aggregate.length }
    : undefined;
  return JSON.stringify({ ...ctx, catalogue });
}

describe('grounded assistant', () => {
  const ctx = attachPayload(GROUNDING_SNAPSHOT, [
    { type: 'shot', team: 'home' },
    { type: 'shot', team: 'away' },
    { type: 'pressure', team: 'home' },
  ], {
    home: 'Partizan',
    away: 'Sarajevo',
    stats: { xg_for: 1.4, shots: 9 },
  });

  it('cites only numbers that exist in the snapshot', () => {
    const questions = [
      'What is the Premier League backtest accuracy?',
      'Summarise the StatsBomb open data catalogue',
      'How many tags did I attach, and how many shots?',
      'What does the match payload say about shots?',
      'Did the multi-season blend win?',
      'Tell me a secret xG that you should not invent',
    ];
    const packed = blob(ctx);
    for (const question of questions) {
      const answer = templateAnswer(question, ctx);
      expect(unsupportedNumbers(answer.answer, packed)).toEqual([]);
      for (const citation of answer.citations) {
        expect(unsupportedNumbers(citation.value, packed)).toEqual([]);
      }
    }
  });

  it('uses the Premier League sample size from the file, not a guessed one', () => {
    const answer = templateAnswer('Premier League model accuracy', ctx);
    expect(answer.answer).toContain('0.4892');
    expect(answer.answer).toContain('372');
    expect(answer.citations.some((c) => c.field === 'model.n' && c.value === '372')).toBe(true);
  });

  it('counts attached tags instead of inventing a rate', () => {
    const answer = templateAnswer('summarise my tags and shots', ctx);
    expect(answer.answer).toContain('3');
    expect(answer.answer).toContain('shot 2');
    expect(answer.answer).not.toMatch(/percent|%/);
  });
});

describe('normalizeTagDataset', () => {
  it('keeps match meta and events and drops nothing that is valid', () => {
    const doc = normalizeTagDataset({
      schema: 'pitchside.tag-dataset.v1',
      match: { title: 'Cup', home: 'Borac', away: 'Velez', competition: 'Premijer liga', country: 'Bosnia' },
      events: [{ id: 'a', t: 12.5, type: 'shot', team: 'home', player: 'A', note: 'near post' }],
    });
    expect(doc.events).toHaveLength(1);
    expect(doc.match.competition).toBe('Premijer liga');
    expect(doc.events[0].team_name).toBe('Borac');
  });

  it('rejects an unknown event type', () => {
    expect(() => normalizeTagDataset({
      schema: 'pitchside.tag-dataset.v1',
      match: { home: 'A', away: 'B' },
      events: [{ t: 1, type: 'goal', team: 'home' }],
    })).toThrow(/unknown type/);
  });
});
