/**
 * Runnable without the Nest install: npx tsx --test test/unit/assistant-grounded.node.test.ts
 * The Jest spec next to the other unit tests covers the same cases when dependencies are installed.
 */
import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { GROUNDING_SNAPSHOT } from '../../src/modules/assistant/grounding.snapshot';
import { attachPayload, templateAnswer, unsupportedNumbers, type GroundingContext } from '../../src/modules/assistant/grounded';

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
    const packed = blob(ctx);
    const questions = [
      'What is the Premier League backtest accuracy?',
      'Summarise the StatsBomb open data catalogue',
      'How many tags did I attach, and how many shots?',
      'What does the match payload say about shots?',
      'Did the multi-season blend win?',
      'Tell me a secret xG that you should not invent',
    ];
    for (const question of questions) {
      const answer = templateAnswer(question, ctx);
      assert.deepEqual(unsupportedNumbers(answer.answer, packed), [], question);
      for (const citation of answer.citations) {
        assert.deepEqual(unsupportedNumbers(citation.value, packed), [], `${question} ${citation.field}`);
      }
    }
  });

  it('uses the Premier League sample size from the file', () => {
    const answer = templateAnswer('Premier League model accuracy', ctx);
    assert.match(answer.answer, /0\.4892/);
    assert.match(answer.answer, /372/);
    assert.ok(answer.citations.some((c) => c.field === 'model.n' && c.value === '372'));
  });

  it('counts attached tags instead of inventing a rate', () => {
    const answer = templateAnswer('summarise my tags and shots', ctx);
    assert.match(answer.answer, /shot 2/);
    assert.doesNotMatch(answer.answer, /percent|%/);
  });
});
