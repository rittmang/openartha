export interface TextInfo {
  id: string;
  title: string;
  original: string;
  language: string;
  edition: string;
  scope: string;
  description: string;
  unit: string;
  section: string;
  available: boolean;
  note?: string;
  credit?: string;
  projection?: string;
  project?: { title: string; url: string };
}

export const texts: readonly TextInfo[] = [
  { id: 'gita', title: 'Bhagavad Gita', original: 'भगवद्गीता', language: 'sa', edition: 'Sanskrit, IAST & English', scope: '18 chapters · 700 verses', description: 'Read Sanskrit, transliteration and English together, with translations and commentaries alongside each verse.', unit: 'verses', section: 'Chapters', available: true },
  { id: 'bible', title: 'Bible', original: 'King James Version', language: 'en', edition: 'KJV (1769) · WEB where KJV is unavailable', scope: '84-book reference catalogue · KJV primary in 66 books', description: 'Read the King James Version with original-language witnesses and Roman reading aids, then compare the World English Bible and available commentaries.', unit: 'references', section: 'Books', available: true, note: 'KJV is the main English translation where available. Additional books and references outside this KJV source retain clearly labelled WEB translations. References follow the 84-book WEB catalogue; Christian traditions differ in their canons and translations.' },
  { id: 'quran', title: 'Qur’an', original: 'القرآن الكريم', language: 'ar', edition: 'Tanzil Uthmani 1.1', scope: '114 surahs · 6,236 numbered ayahs', description: 'Read each ayah in Arabic, follow a Roman reading aid, and compare two English translations with their translator notes. The Tanzil Arabic and separate opening basmalas are preserved.', unit: 'ayahs', section: 'Surahs', available: true },
  { id: 'valmiki-ramayana', title: 'Valmiki Ramayana', original: 'वाल्मीकि रामायण', language: 'sa-Deva', edition: 'GRETIL · Critical edition', scope: '7 kāṇḍas · stored for verification', description: 'The supplied critical-edition text has been imported and verified across all seven kāṇḍas.', unit: 'verses', section: 'Kāṇḍas', available: false, note: 'Public reading is awaiting review of the source’s CC BY-NC-SA 4.0 conditions. The imported text remains stored for verification.' },
  { id: 'ramcharitmanas', title: 'Ramcharitmanas', original: 'रामचरितमानस', language: 'hi', edition: 'Supplied seven-kāṇḍa collection', scope: '7 kāṇḍas · source review pending', description: 'The supplied collection has been imported with its mixed verse forms and source ordering intact.', unit: 'blocks', section: 'Kāṇḍas', available: false, note: 'Public reading is awaiting source-rights review and resolution of incomplete opening invocations and defective source numbering. The collection is not presented as a complete verified edition.' },
  { id: 'diamond-sutra', title: 'Diamond Sutra', original: '金剛般若波羅蜜經', language: 'zh', edition: 'CBETA · Kumārajīva (T235)', scope: 'Imported edition · source review pending', description: 'The supplied Chinese edition has been imported for verification, retaining its original structure and source evidence.', unit: 'passages', section: 'Sections', available: false, note: 'Public reading is awaiting review of CBETA’s noncommercial and source-header conditions.' },
];

export const getText = (id: string) => texts.find((text) => text.id === id);
// The immutable reference/source edition stays independent of reader preference.
export const sourceEditionTitle = (text: TextInfo) => text.id === 'bible' ? 'World English Bible' : text.edition;
export const readingTexts = texts.filter((text) => text.available);
export const pendingTexts = texts.filter((text) => !text.available);
export const textHref = (text: TextInfo, path: readonly string[] = []) => `/${text.id}${path.length ? `/${path.map(encodeURIComponent).join('/')}` : ''}`;
export const textDirection = (language: string) => !language.includes('Latn') && ['ar', 'he', 'arc'].includes(language.split('-')[0]) ? 'rtl' as const : 'ltr' as const;
