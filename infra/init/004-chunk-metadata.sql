-- Preserve source provenance in the business chunk table so re-indexing can restore vector metadata.
ALTER TABLE t_knowledge_chunk
    ADD COLUMN IF NOT EXISTS metadata_json TEXT;

COMMENT ON COLUMN t_knowledge_chunk.metadata_json IS '来源元数据JSON';
