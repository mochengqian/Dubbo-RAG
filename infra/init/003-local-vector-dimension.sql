-- Local resource profile: Qwen3-Embedding-0.6B supports output dimensions up to 1024.
-- Keep the upstream schema untouched and adapt only the derived local PostgreSQL image.
DROP INDEX IF EXISTS idx_kv_embedding;
ALTER TABLE t_knowledge_vector
    ALTER COLUMN embedding TYPE vector(1024);
CREATE INDEX idx_kv_embedding
    ON t_knowledge_vector USING hnsw (embedding vector_cosine_ops);
