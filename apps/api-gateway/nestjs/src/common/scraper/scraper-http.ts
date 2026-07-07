const DEFAULT_UA =
  'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36';

const BROWSER_HEADERS = {
  'User-Agent': DEFAULT_UA,
  Accept: 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
  'Accept-Language': 'en-US,en;q=0.9',
  'Accept-Encoding': 'gzip, deflate, br',
  'Cache-Control': 'no-cache',
  'Sec-Fetch-Dest': 'document',
  'Sec-Fetch-Mode': 'navigate',
  'Sec-Fetch-Site': 'none',
  'Sec-Fetch-User': '?1',
  'Upgrade-Insecure-Requests': '1',
};

export async function fetchHtml(
  url: string,
  options?: { timeoutMs?: number; headers?: Record<string, string>; useBrowser?: boolean },
): Promise<string> {
  if (options?.useBrowser) {
    return fetchHtmlWithPuppeteer(url, options);
  }

  const timeoutMs = options?.timeoutMs ?? 30000;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(url, {
      signal: controller.signal,
      headers: {
        ...BROWSER_HEADERS,
        Referer: new URL(url).origin + '/',
        ...options?.headers,
      },
    });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status} for ${url}`);
    }
    return await response.text();
  } finally {
    clearTimeout(timer);
  }
}

export async function launchStealthBrowser(headless = true) {
  const puppeteerExtra = (await import('puppeteer-extra')).default;
  const StealthPlugin = (await import('puppeteer-extra-plugin-stealth')).default;
  puppeteerExtra.use(StealthPlugin());
  return puppeteerExtra.launch({
    headless,
    args: [
      '--no-sandbox',
      '--disable-setuid-sandbox',
      '--disable-dev-shm-usage',
      '--disable-blink-features=AutomationControlled',
    ],
  });
}

export type PuppeteerBrowser = Awaited<ReturnType<typeof launchStealthBrowser>>;

function parseCookieHeader(cookieHeader: string, domain: string) {
  return cookieHeader
    .split(';')
    .map((part) => part.trim())
    .filter(Boolean)
    .map((part) => {
      const eq = part.indexOf('=');
      if (eq <= 0) return null;
      return {
        name: part.slice(0, eq).trim(),
        value: part.slice(eq + 1).trim(),
        domain,
      };
    })
    .filter((cookie): cookie is { name: string; value: string; domain: string } => cookie != null);
}

async function applyEnvCookies(page: { setCookie: (...cookies: object[]) => Promise<void> }, domain: string) {
  const raw = process.env.FBREF_COOKIES?.trim();
  if (!raw) return;
  const cookies = parseCookieHeader(raw, domain);
  if (cookies.length) {
    await page.setCookie(...cookies);
  }
}

export async function fetchPageHtmlWithBrowser(
  browser: PuppeteerBrowser,
  url: string,
  options?: { timeoutMs?: number; headers?: Record<string, string>; cookieDomain?: string },
): Promise<string> {
  const timeoutMs = options?.timeoutMs ?? 45000;
  const page = await browser.newPage();

  try {
    await page.setViewport({ width: 1366, height: 768 });
    await page.setUserAgent(options?.headers?.['User-Agent'] ?? DEFAULT_UA);
    await page.setExtraHTTPHeaders({
      'Accept-Language': 'en-US,en;q=0.9',
      ...options?.headers,
    });
    await applyEnvCookies(page, options?.cookieDomain ?? new URL(url).hostname);
    const response = await page.goto(url, { waitUntil: 'networkidle2', timeout: timeoutMs });
    if (!response || response.status() >= 400) {
      throw new Error(`HTTP ${response?.status() ?? 'unknown'} for ${url}`);
    }
    return await page.content();
  } finally {
    await page.close();
  }
}

export async function fetchHtmlWithPuppeteer(
  url: string,
  options?: { timeoutMs?: number; headers?: Record<string, string>; cookieDomain?: string },
): Promise<string> {
  const browser = await launchStealthBrowser(true);
  try {
    return await fetchPageHtmlWithBrowser(browser, url, options);
  } finally {
    await browser.close();
  }
}

export function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export function parseNum(v: string | null | undefined): number | null {
  if (v == null || v === '') return null;
  const cleaned = v.replace(/,/g, '').trim();
  const n = Number(cleaned);
  return Number.isFinite(n) ? n : null;
}
