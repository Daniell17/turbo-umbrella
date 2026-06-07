/**
 * Live scrape test — no server required.
 * Usage: node scripts/scrape-understat.mjs [slug] [season]
 */
import puppeteer from 'puppeteer';

const slug = process.argv[2] ?? 'EPL';
const season = Number(process.argv[3] ?? new Date().getFullYear());
const pageUrl = `https://understat.com/league/${slug}/${season}`;
const apiNeedle = `/getLeagueData/${slug}/${season}`;

const browser = await puppeteer.launch({
  headless: true,
  args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage'],
});

try {
  const page = await browser.newPage();
  let apiPayload = null;

  page.on('response', async (response) => {
    if (!response.url().includes(apiNeedle) || response.status() !== 200) return;
    try {
      apiPayload = await response.json();
    } catch {
      /* ignore */
    }
  });

  await page.setUserAgent(
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
  );
  console.log('Scraping', pageUrl);
  await page.goto(pageUrl, { waitUntil: 'domcontentloaded', timeout: 45000 });

  const deadline = Date.now() + 30000;
  while (!apiPayload && Date.now() < deadline) {
    await new Promise((r) => setTimeout(r, 250));
  }

  if (!apiPayload?.dates) {
    console.error('FAIL: getLeagueData not captured');
    process.exit(1);
  }

  const matches = Object.values(apiPayload.dates);
  const teams = Object.values(apiPayload.teams ?? {});
  const sample = matches.find((m) => m.isResult && m.xG);
  console.log('OK', { slug, season, matches: matches.length, teams: teams.length });
  if (sample) {
    console.log('Sample', {
      id: sample.id,
      home: sample.h?.title,
      away: sample.a?.title,
      xG: sample.xG,
      goals: sample.goals,
    });
  }
} finally {
  await browser.close();
}
