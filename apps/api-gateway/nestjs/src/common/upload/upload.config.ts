export const ALLOWED_VIDEO_MIME_TYPES = new Set([
  'video/mp4',
  'video/webm',
  'video/quicktime',
  'video/x-msvideo',
  'video/x-matroska',
]);

const SIZE_UNITS: Record<string, number> = {
  B: 1,
  KB: 1024,
  MB: 1024 ** 2,
  GB: 1024 ** 3,
};

export function parseMaxFileSize(value: string | number | undefined, fallbackBytes = 100 * 1024 ** 2): number {
  if (typeof value === 'number' && Number.isFinite(value)) {
    return value;
  }

  const raw = String(value ?? '').trim();
  if (!raw) {
    return fallbackBytes;
  }

  const match = raw.match(/^(\d+(?:\.\d+)?)\s*(B|KB|MB|GB)?$/i);
  if (!match) {
    return fallbackBytes;
  }

  const amount = Number(match[1]);
  const unit = (match[2] ?? 'B').toUpperCase();
  return Math.round(amount * (SIZE_UNITS[unit] ?? 1));
}
