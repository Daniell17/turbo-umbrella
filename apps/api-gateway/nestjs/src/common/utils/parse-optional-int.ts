/** Parse optional query ints. Nest always passes undefined explicitly, so TS defaults don't apply. */
export function parseOptionalInt(
  raw: string | number | undefined | null,
  fallback: number,
  opts?: { min?: number; max?: number },
): number {
  if (raw === undefined || raw === null || raw === '') return fallback;
  const n = typeof raw === 'number' ? raw : parseInt(String(raw), 10);
  if (!Number.isFinite(n)) return fallback;
  let out = n;
  if (opts?.min != null && out < opts.min) out = opts.min;
  if (opts?.max != null && out > opts.max) out = opts.max;
  return out;
}
