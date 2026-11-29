import summaries from '@/corpus/catalogs/gita-translations.json';

export type TranslationCorpus = (typeof summaries)[number];
export const translations: TranslationCorpus[] = summaries;
export const translationAuthors = translations.map((translation) => ({
  id: translation.id,
  sourceKey: translation.source.id,
  displayName: translation.translator,
  availableFields: ['et'],
  publicFields: ['et'],
  rightsStatus: 'full-text-allowed',
  rightsNote: `${translation.source.rights}. ${translation.title}, ${translation.editionYear} edition; Project Gutenberg ebook #${translation.source.ebookNumber}. ${translation.reviewStatus}.`,
  sourceId: translation.source.id,
  sourceUrl: translation.source.catalogUrl,
  corpusVersion: translation.corpusVersion,
}));

export function translationSummary(translation: TranslationCorpus) {
  const metadata = translation;
  return {
    ...metadata,
    route: `/gita/commentaries/${translation.id}`,
    apiRoot: `/api/v2/commentaries/authors/${translation.id}`,
    downloadUrl: `/data/${translation.corpusVersion}/translation.json`,
  };
}
