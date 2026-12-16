-- Day 3 · block 3.2 · DOCUMENTS: the same four steps as the tables, in the same pipeline.
-- Land, parse, cut. The search index follows the last table (the job calls sync()).

-- 1 · land: a new version of the same file counts as new
CREATE OR REFRESH STREAMING TABLE documentos_bronze
COMMENT 'Bronze. One row per version of each PDF: the bytes, the path, the time, and who may read it. Fictional documents.'
AS SELECT path, modificationTime, length, content, 'retencao' AS access_group
FROM STREAM read_files('/Volumes/_landing/retencao/regulamento/', format => 'binaryFile', allowOverwrites => true);

-- 2 · parse: the step you pay for, so protect it from a full refresh
CREATE OR REFRESH STREAMING TABLE _silver.retencao.documentos_parsed
COMMENT 'Silver. One row per version of each PDF, parsed once by ai_parse_document. Fictional documents.'
TBLPROPERTIES ('pipelines.reset.allowed' = 'false')
AS SELECT path, modificationTime, access_group,
          ai_parse_document(content, map('version', '2.0')) AS parsed
FROM STREAM(documentos_bronze);

-- one row per article: join the parsed elements back into text and cut where a line starts with art-NN
CREATE TEMPORARY VIEW artigos AS
SELECT concat(regexp_extract(path, r'([^/]+)$', 1), '#', regexp_extract(pedaco, r'(art-\d{2})', 1)) AS id,
       regexp_extract(pedaco, r'(art-\d{2})', 1)        AS chunk_id,
       trim(regexp_replace(pedaco, r'^[#\s]*', ''))      AS chunk_to_embed,
       path, modificationTime, access_group
FROM (
  SELECT path, modificationTime, access_group,
         explode(split(array_join(transform(CAST(parsed:document:elements AS ARRAY<VARIANT>), e -> CAST(e:content AS STRING)), '\n'),
                       r'(?m)(?=^#*\s*art-\d{2}\s*·)')) AS pedaco
  FROM STREAM(_silver.retencao.documentos_parsed)
)
WHERE pedaco RLIKE r'^#*\s*art-\d{2}\s*·';

-- 3 · cut: the new version replaces every article of its file
CREATE OR REFRESH STREAMING TABLE _gold.retencao.regulamento_chunks
COMMENT 'Gold. The plan regulation, one row per article, from the newest version of each file. Fictional plan.'
TBLPROPERTIES ('delta.enableChangeDataFeed' = 'true');

CREATE FLOW artigos_novos AS INSERT INTO _gold.retencao.regulamento_chunks BY NAME
REPLACE USING (path) SEQUENCE BY modificationTime
SELECT * FROM STREAM(artigos);

-- 4 · serve: the search index does not read this table directly.
-- Measured on 15 Dec 2026 in this workspace: a Delta Sync index accepts neither the table of a REPLACE USING flow
-- nor a materialized view over it. So the job task after this pipeline copies the articles in force to the plain
-- Delta table _gold.retencao.regulamento_artigos and then calls sync() on the index (tasks/sync_index).
