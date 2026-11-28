-- Six-table reading core. Additive; applied only inside an owned transaction.
CREATE SCHEMA openartha;
CREATE TABLE openartha.works (id TEXT PRIMARY KEY);
CREATE TABLE openartha.revisions (
 id TEXT PRIMARY KEY,
 edition_id TEXT NOT NULL,
 work_id TEXT NOT NULL REFERENCES openartha.works(id),
 title TEXT NOT NULL, language TEXT NOT NULL, kind TEXT NOT NULL,
 source_json TEXT NOT NULL CHECK(source_json::json IS NOT NULL),
 metadata_json TEXT NOT NULL CHECK(metadata_json::json IS NOT NULL),
 header_json TEXT NOT NULL CHECK(header_json::json IS NOT NULL),
 checksum TEXT NOT NULL UNIQUE,
 record_count BIGINT NOT NULL CHECK(record_count >= 0)
);
CREATE INDEX revisions_work ON openartha.revisions(work_id, edition_id);
CREATE TABLE openartha.units (
 id TEXT PRIMARY KEY,
 revision_id TEXT NOT NULL REFERENCES openartha.revisions(id),
 source_key TEXT NOT NULL,
 ordinal BIGINT NOT NULL CHECK(ordinal >= 0),
 kind TEXT NOT NULL, text TEXT NOT NULL, text_checksum TEXT NOT NULL,
 metadata_json TEXT NOT NULL CHECK(metadata_json::json IS NOT NULL),
 extras_json TEXT NOT NULL CHECK(extras_json::json IS NOT NULL),
 UNIQUE(revision_id, source_key), UNIQUE(revision_id, ordinal),
 UNIQUE(id, revision_id)
);
CREATE TABLE openartha.reference_entries (
 id TEXT PRIMARY KEY,
 work_id TEXT NOT NULL REFERENCES openartha.works(id),
 system TEXT NOT NULL,
 path_json TEXT NOT NULL CHECK(path_json::json IS NOT NULL),
 UNIQUE(work_id, system, path_json)
);
CREATE TABLE openartha.realizations (
 reference_id TEXT NOT NULL REFERENCES openartha.reference_entries(id),
 revision_id TEXT NOT NULL REFERENCES openartha.revisions(id),
 unit_id TEXT NOT NULL,
 ref_ordinal BIGINT NOT NULL CHECK(ref_ordinal >= 0),
 role TEXT NOT NULL CHECK(role IN ('primary', 'additional')),
 state TEXT NOT NULL CHECK(state IN ('present', 'omitted', 'partial')),
 start_offset BIGINT NOT NULL CHECK(start_offset >= 0),
 end_offset BIGINT NOT NULL CHECK(end_offset >= start_offset),
 descriptor_json TEXT NOT NULL CHECK(descriptor_json::json IS NOT NULL),
 PRIMARY KEY(unit_id, ref_ordinal),
 FOREIGN KEY(unit_id, revision_id) REFERENCES openartha.units(id, revision_id)
);
CREATE INDEX realizations_lookup ON openartha.realizations(reference_id, revision_id);
CREATE TABLE openartha.relations (
 id TEXT PRIMARY KEY,
 unit_id TEXT NOT NULL REFERENCES openartha.units(id),
 target_reference_id TEXT NOT NULL REFERENCES openartha.reference_entries(id),
 ordinal BIGINT NOT NULL CHECK(ordinal >= 0),
 predicate TEXT NOT NULL,
 descriptor_json TEXT NOT NULL CHECK(descriptor_json::json IS NOT NULL),
 UNIQUE(unit_id, ordinal)
);
CREATE INDEX relations_target ON openartha.relations(target_reference_id, predicate);
