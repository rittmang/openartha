export interface ReferenceEntry { id: string; path: string[]; ordinal: number; refOrdinal: number; anchorIndex?: number }
export interface ReferenceSystem {
  id: string; title: string; components: string[]; sectionDepths: number[];
  anchorRevision: string; references?: ReferenceEntry[];
  storage?: 'database'; anchorRevisions?: string[]; referenceCount?: number; firstReference?: ReferenceEntry;
}
export interface Work {
  id: string; title: string; originalTitle: string; language: string;
  defaultVersion: string; defaultSystem: string; referenceSystems: ReferenceSystem[];
  coverage?: unknown;
}
export interface Revision {
  id: string; versionId: string; datasetId: string; workId: string; title: string;
  language: string; kind: string; checksum: string; recordCount: number; current: boolean;
  source?: Record<string, unknown>; attribution?: string; notices?: string[]; coverage?: unknown;
  firstReference?: { system: string; path: string[] };
}
export interface Release {
  id: string; checksum: string; corpusChecksum: string; backendMarker: string;
  offsetUnit: string; normalization: string; works: Work[]; revisions: Revision[];
  access?: 'public' | 'local-research'; previousRelease?: string;
}
export interface ReferenceSelection { workId: string; system: ReferenceSystem; path?: string[]; scope?: 'exact' | 'section' }
export type Row = Record<string, unknown>;
export interface Reader { query(sql: string, values?: unknown[]): Promise<Row[]> }
export interface Session { reader: Reader; close(): Promise<void> }
export type OpenReader = (release: Release) => Promise<Session>;
