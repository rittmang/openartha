import application from 'vinext/server/fetch-handler';
import { createArtifactDelivery } from './app/lib/artifact-delivery';
import { withSharedSocialImage } from './app/lib/shared-social-image';
const worker = {
  async fetch(request: Request, env: never, ctx: ExecutionContext) {
    const deliver = createArtifactDelivery({ cache: (caches as unknown as { default: Cache }).default, waitUntil: promise => ctx.waitUntil(promise), rewriteHtml: withSharedSocialImage });
    return await deliver(request) ?? application.fetch(request, env, ctx);
  },
};
export default worker;
