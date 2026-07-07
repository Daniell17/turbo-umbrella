/**
 * Bootstrap Upstash QStash for Understat scraper jobs.
 * Reads turbo-umbrella/.env (or nestjs/.env) and writes signing keys + callback URL hints.
 *
 * Usage: node scripts/setup-upstash-qstash.mjs [public-callback-base-url]
 */
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const envPaths = [
  resolve(__dirname, '../../../../.env'),
  resolve(__dirname, '../../../.env'),
  resolve(__dirname, '../.env'),
];

function loadEnvFile() {
  for (const path of envPaths) {
    if (!existsSync(path)) continue;
    const text = readFileSync(path, 'utf8');
    for (const line of text.split('\n')) {
      const trimmed = line.trim();
      if (!trimmed || trimmed.startsWith('#')) continue;
      const eq = trimmed.indexOf('=');
      if (eq === -1) continue;
      const key = trimmed.slice(0, eq).trim();
      const value = trimmed.slice(eq + 1).trim();
      if (!(key in process.env)) {
        process.env[key] = value;
      }
    }
    return path;
  }
  return null;
}

function upsertEnv(path, updates) {
  let text = existsSync(path) ? readFileSync(path, 'utf8') : '';
  for (const [key, value] of Object.entries(updates)) {
    const re = new RegExp(`^${key}=.*$`, 'm');
    const line = `${key}=${value}`;
    text = re.test(text) ? text.replace(re, line) : `${text.trimEnd()}\n${line}\n`;
  }
  writeFileSync(path, text.endsWith('\n') ? text : `${text}\n`, 'utf8');
}

const envPath = loadEnvFile();
const token = process.env.QSTASH_TOKEN;
const qstashUrl = (process.env.QSTASH_URL || 'https://qstash.upstash.io').replace(/\/$/, '');
const callbackArg = process.argv[2];

if (!envPath) {
  console.error('No .env file found');
  process.exit(1);
}

if (!token) {
  console.error('QSTASH_TOKEN missing in .env');
  process.exit(1);
}

console.log('Using env file:', envPath);
console.log('QStash URL:', qstashUrl);
console.log('Validating QSTASH_TOKEN with Upstash...');

const keysRes = await fetch(`${qstashUrl}/v2/keys`, {
  headers: { Authorization: `Bearer ${token}` },
});
const keysBody = await keysRes.json();

if (!keysRes.ok) {
  console.error('\nQStash token rejected:', keysBody.error ?? keysRes.status);
  console.error(`
The value in QSTASH_TOKEN is not a valid QStash token.
Get the correct token from: https://console.upstash.com/qstash
  → QStash → Settings → QSTASH_TOKEN
It usually looks like a long JWT (eyJ...), not a UUID.
`);
  process.exit(1);
}

const updates = {
  QSTASH_URL: qstashUrl,
  QSTASH_CURRENT_SIGNING_KEY: keysBody.current,
  QSTASH_NEXT_SIGNING_KEY: keysBody.next,
  QSTASH_ENABLED: 'true',
  QSTASH_VERIFY_SIGNATURE: 'true',
  QSTASH_RETRIES: process.env.QSTASH_RETRIES || '3',
  UNDERSTAT_QSTASH_LEAGUE_STAGGER_SECONDS:
    process.env.UNDERSTAT_QSTASH_LEAGUE_STAGGER_SECONDS || '120',
  UNDERSTAT_QSTASH_CRON: process.env.UNDERSTAT_QSTASH_CRON || '0 6 * * *',
};

if (callbackArg) {
  updates.QSTASH_CALLBACK_BASE_URL = callbackArg.replace(/\/$/, '');
} else if (!process.env.QSTASH_CALLBACK_BASE_URL && process.env.RENDER_EXTERNAL_URL) {
  updates.QSTASH_CALLBACK_BASE_URL = `${process.env.RENDER_EXTERNAL_URL.replace(/\/$/, '')}/api/v1`;
}

upsertEnv(envPath, updates);

console.log('\nUpdated .env with QStash signing keys.');
if (updates.QSTASH_CALLBACK_BASE_URL) {
  console.log('Callback base:', updates.QSTASH_CALLBACK_BASE_URL);
} else {
  console.log(
    'Set QSTASH_CALLBACK_BASE_URL manually, or re-run:\n  node scripts/setup-upstash-qstash.mjs https://your-api.onrender.com/api/v1',
  );
}

const { Client } = await import('@upstash/qstash');
const client = new Client({ token, baseUrl: qstashUrl });
const callbackBase =
  updates.QSTASH_CALLBACK_BASE_URL || process.env.QSTASH_CALLBACK_BASE_URL;

if (callbackBase) {
  const destination = `${callbackBase.replace(/\/$/, '')}/stats/jobs/run`;
  const cron = updates.INGESTION_QSTASH_CRON ?? updates.UNDERSTAT_QSTASH_CRON ?? '0 4 * * *';
  const existing = await client.schedules.list();
  for (const schedule of existing.filter((s) => s.destination === destination)) {
    await client.schedules.delete(schedule.scheduleId);
    console.log('Removed old schedule', schedule.scheduleId);
  }
  const created = await client.schedules.create({
    destination,
    cron,
    body: JSON.stringify({ type: 'sync-all', source: 'all' }),
  });
  console.log(`Created daily ingestion schedule ${created.scheduleId} (${cron})`);
  console.log('Destination:', destination);
} else {
  console.log('Skipped schedule creation — no callback URL yet.');
}

console.log('\nDone. Restart the API gateway to pick up changes.');
