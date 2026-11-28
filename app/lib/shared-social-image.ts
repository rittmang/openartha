// Apply the shared card to already-published HTML without rebuilding the corpus.
// HTMLRewriter streams the document; it never buffers or assembles reading text.
export const sharedSocialImageVersion = 'shared-og-v1';
const image = 'https://openartha.rittmang.xyz/og.png';
const metadata = new Map([
  ['og:image', image],
  ['og:image:width', '1200'],
  ['og:image:height', '630'],
  ['og:image:alt', 'OpenArtha — Find meaning. Follow it to the source.'],
  ['twitter:card', 'summary_large_image'],
  ['twitter:image', image],
]);

export function withSharedSocialImage(response: Response): Response {
  const seen = new Set<string>();
  return new HTMLRewriter()
    .on('head meta', {
      element(element) {
        const key = element.getAttribute('property') || element.getAttribute('name') || '';
        const value = metadata.get(key);
        if (value === undefined) return;
        if (seen.has(key)) element.remove();
        else {
          seen.add(key);
          element.setAttribute('content', value);
        }
      },
    })
    .on('head', {
      element(element) {
        element.onEndTag(end => {
          const missing = [...metadata].filter(([key]) => !seen.has(key));
          end.before(missing.map(([key, value]) =>
            `<meta ${key.startsWith('og:') ? 'property' : 'name'}="${key}" content="${value}">`
          ).join(''), { html: true });
        });
      },
    })
    .transform(response);
}
