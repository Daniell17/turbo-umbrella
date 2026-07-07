import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'fs';
import { join } from 'path';

const BASE_DIR = join(process.cwd(), '.cache', 'scrapers');

export function readScraperFileCache<T>(source: string, key: string): T | null {
  try {
    const path = join(BASE_DIR, source, `${key}.json`);
    if (!existsSync(path)) return null;
    return JSON.parse(readFileSync(path, 'utf8')) as T;
  } catch {
    return null;
  }
}

export function writeScraperFileCache(source: string, key: string, payload: unknown): void {
  try {
    const dir = join(BASE_DIR, source);
    if (!existsSync(dir)) {
      mkdirSync(dir, { recursive: true });
    }
    writeFileSync(join(dir, `${key}.json`), JSON.stringify(payload), 'utf8');
  } catch {
    /* non-fatal */
  }
}
