FROM pgvector/pgvector:0.8.1-pg16

COPY resources/database/schema_pg.sql /docker-entrypoint-initdb.d/001-schema.sql
COPY resources/database/init_data_pg.sql /docker-entrypoint-initdb.d/002-init-data.sql
COPY infra/init/003-local-vector-dimension.sql /docker-entrypoint-initdb.d/003-local-vector-dimension.sql
COPY infra/init/004-chunk-metadata.sql /docker-entrypoint-initdb.d/004-chunk-metadata.sql
