import { createHash } from 'node:crypto';
import previousRelease from '../../../corpus/catalogs/releases/gita-bootstrap.json' with { type: 'json' };
import publishedRelease from '../../../corpus/catalogs/releases/expanded-public.json' with { type: 'json' };
import type { Release } from './types.ts';

export const CONTRACT = '3.0.0-preview.1';
export const MAX_PAGE = 100;
export const DEFAULT_PAGE = 20;
export const MAX_RESPONSE = 1024 * 1024;
export const MAX_SECTION_REFERENCES = 10000;
export const bootstrapRelease: Release = previousRelease;
export const currentRelease: Release = publishedRelease as Release;
export const publicReleases: readonly Release[] = [currentRelease, bootstrapRelease];
export const hash = (value: string) => createHash('sha256').update(value, 'utf8').digest('hex');
export function canonical(value: unknown): string {
  if (value === null || typeof value !== 'object') return JSON.stringify(value);
  if (Array.isArray(value)) return `[${value.map(canonical).join(',')}]`;
  const object = value as Record<string, unknown>;
  return `{${Object.keys(object).sort().map((key) => `${JSON.stringify(key)}:${canonical(object[key])}`).join(',')}}`;
}
export class ApiError extends Error {
  status: number;
  code: string;
  constructor(status: number, code: string, message: string) { super(message); this.status = status; this.code = code; }
}
export function requireValue(condition: unknown, status: number, code: string, message: string): asserts condition {
  if (!condition) throw new ApiError(status, code, message);
}
export function resolveRelease(url: URL, fallback: Release, available: readonly Release[]): Release {
  requireValue(url.searchParams.getAll('release').length <= 1, 400, 'INVALID_QUERY', 'Repeated query parameter: release.');
  const requested = url.searchParams.get('release');
  requireValue(requested !== '', 400, 'INVALID_QUERY', 'Query parameter release cannot be empty.');
  const resource = /^\/api\/v3\/releases\/([^/]+)\/?$/.exec(url.pathname)?.[1];
  let resourceId: string | undefined;
  try { resourceId = resource && decodeURIComponent(resource); } catch { throw new ApiError(400, 'INVALID_PATH', 'Malformed URL encoding.'); }
  requireValue(!requested || !resourceId || requested === resourceId, 400, 'INVALID_QUERY', 'Release resource and selection must match.');
  const id = requested || resourceId || fallback.id;
  const release = available.find((r) => r.id === id);
  requireValue(release, 404, 'RELEASE_NOT_FOUND', 'Unknown corpus release.');
  return release;
}
export function integer(value: unknown): number {
  const number = Number(value);
  requireValue(Number.isSafeInteger(number) && number >= 0, 503, 'CORPUS_INTEGRITY', 'Stored corpus coordinates are invalid.');
  return number;
}
export function parsePath(value: string | null): string[] {
  let path: unknown;
  try { path = JSON.parse(value || 'null'); } catch { /* checked below */ }
  requireValue(Array.isArray(path) && path.length > 0 && path.length <= 16 && path.every((v) => typeof v === 'string' && v.length > 0 && v.length <= 128 && v.isWellFormed()),
    400, 'INVALID_PATH', 'path must be a JSON array of 1–16 nonempty strings, each at most 128 UTF-16 code units.');
  return path as string[];
}
export function pageLimit(params: URLSearchParams) {
  const value = params.get('limit') || String(DEFAULT_PAGE);
  requireValue(/^[1-9]\d{0,2}$/.test(value) && Number(value) <= MAX_PAGE, 400, 'INVALID_LIMIT', `limit must be an integer from 1 to ${MAX_PAGE}.`);
  return Number(value);
}
export function cursorContext(release: Release, operation: string, filters: unknown): string {
  return hash(canonical({ release: release.id, checksum: release.checksum, operation, filters }));
}
export function readCursor(value: string | null, context: string): (string | number)[] | null {
  if (!value) return null;
  let decoded;
  try {
    if (value.length > 2048 || !/^[A-Za-z0-9_-]+$/.test(value)) throw new Error();
    decoded = JSON.parse(Buffer.from(value, 'base64url').toString('utf8'));
    if (Buffer.from(JSON.stringify(decoded)).toString('base64url') !== value) throw new Error();
  } catch { throw new ApiError(400, 'INVALID_CURSOR', 'Malformed pagination cursor.'); }
  requireValue(decoded && typeof decoded === 'object' && !Array.isArray(decoded)
    && decoded.v === 1 && decoded.context === context && Array.isArray(decoded.position) && decoded.position.length <= 5
    && decoded.position.every((v: unknown) => (typeof v === 'number' && Number.isSafeInteger(v) && v >= 0) || (typeof v === 'string' && v.length <= 256)),
  400, 'INVALID_CURSOR', 'The cursor does not match this release, selection, ordering or page size.');
  return decoded.position;
}
export function makeCursor(context: string, position: (string | number)[]) {
  return Buffer.from(JSON.stringify({ v: 1, context, position })).toString('base64url');
}
