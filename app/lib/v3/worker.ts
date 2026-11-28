import { env } from 'cloudflare:workers';
import { createHandler } from './http.ts';
import { postgresReader } from './postgres.ts';

export const handle = createHandler(postgresReader(() => env.OPENARTHA_DATABASE_URL));
