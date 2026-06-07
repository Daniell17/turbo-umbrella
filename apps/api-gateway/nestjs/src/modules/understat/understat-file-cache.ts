import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'fs';
import { join } from 'path';

const CACHE_DIR = join(process.cwd(), '.cache', 'understat');

export function readUnderstatFileCache<T>(key: string): T | null {
  try {
    const path = join(CACHE_DIR, `${key}.json`);
    if (!existsSync(path)) return null;
    return JSON.parse(readFileSync(path, 'utf8')) as T;
  } catch {
    return null;
  }
}

export function writeUnderstatFileCache(key: string, payload: unknown): void {
  try {
    if (!existsSync(CACHE_DIR)) {
      mkdirSync(CACHE_DIR, { recursive: true });
    }
    writeFileSync(join(CACHE_DIR, `${key}.json`), JSON.stringify(payload), 'utf8');
  } catch {
    /* non-fatal — redis/in-memory may still hold data */
  }
}
