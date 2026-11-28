// The checked-in exports are import/review evidence. Deployment downloads come
// from the pinned B2 release, so they must not consume the app's asset quota.
import { rmSync } from 'node:fs';
rmSync('dist/client/data', { recursive: true, force: true });
