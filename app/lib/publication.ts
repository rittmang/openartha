import pin from '../../corpus/publication/active.json' with { type: 'json' };
export const publication = pin;
export async function publishedJson<T>(key: string, work?: string): Promise<T> {
  const workPins: Record<string,string> = pin.workReleases;
  const workId = work || key.split('/')[0];
  const release = Object.hasOwn(workPins, workId) ? workPins[workId] : pin.release;
  const url = `${pin.origin}/pub/${release}/${key}`;
  const response = await fetch(url, { cf: { cacheEverything: true, cacheTtl: 31536000 } } as RequestInit);
  if (!response.ok) throw new Error('Published corpus unavailable');
  const size = Number(response.headers.get('content-length'));
  if (size > pin.maxObjectBytes) throw new Error('Published object exceeds bounds');
  const bytes = await response.arrayBuffer();
  if (bytes.byteLength > pin.maxObjectBytes) throw new Error('Published object exceeds bounds');
  return JSON.parse(new TextDecoder().decode(bytes)) as T;
}
