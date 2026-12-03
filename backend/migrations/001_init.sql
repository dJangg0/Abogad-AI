CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- 1. Statutes / Laws Master Table
CREATE TABLE laws (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    slug VARCHAR(120) UNIQUE NOT NULL,          -- e.g., 'ra-10173', '1987-const'
    code_number VARCHAR(80) NOT NULL,           -- e.g., 'Republic Act No. 10173'
    title TEXT NOT NULL,                        -- e.g., 'Data Privacy Act of 2012'
    category VARCHAR(80) NOT NULL,              -- e.g., 'Constitutional', 'Criminal', 'Civil', 'Labor', 'Special Penal'
    date_enacted DATE,
    summary TEXT,
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_laws_category ON laws(category);
CREATE INDEX idx_laws_code_trgm ON laws USING gin (code_number gin_trgm_ops);

-- 2. Granular Provisions (RAG Chunks + Handbook Reader Nodes)
CREATE TABLE law_provisions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    law_id UUID NOT NULL REFERENCES laws(id) ON DELETE CASCADE,
    parent_heading TEXT,                        -- e.g., 'Book II, Title VIII - Crimes Against Persons'
    section_number VARCHAR(80) NOT NULL,        -- e.g., 'Article 248' or 'Section 11'
    section_title TEXT,                         -- e.g., 'Murder'
    anchor_id VARCHAR(100) NOT NULL,            -- e.g., 'art-248', 'sec-11'
    sort_order INT NOT NULL,
    content TEXT NOT NULL,                      -- Clean text displayed in Handbook Reader
    embedding_text TEXT NOT NULL,               -- Contextualized text used for embedding & FTS
    embedding vector(1024),                     -- bge-m3 dimension (the handoff's 1536 is for OpenAI)
    fts tsvector GENERATED ALWAYS AS (
        to_tsvector('english', coalesce(section_number, '') || ' ' || coalesce(section_title, '') || ' ' || embedding_text)
    ) STORED,
    UNIQUE (law_id, anchor_id)
);

CREATE INDEX idx_provisions_law_order ON law_provisions(law_id, sort_order);
CREATE INDEX idx_provisions_fts ON law_provisions USING gin(fts);
CREATE INDEX idx_provisions_hnsw ON law_provisions
    USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64);

-- 3. Pre-Generated Flashcards Table
CREATE TABLE flashcards (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    law_id UUID NOT NULL REFERENCES laws(id) ON DELETE CASCADE,
    provision_id UUID REFERENCES law_provisions(id) ON DELETE SET NULL,
    category VARCHAR(80) NOT NULL,
    difficulty VARCHAR(20) NOT NULL CHECK (difficulty IN ('basic', 'bar-level')),
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    legal_basis VARCHAR(160) NOT NULL,          -- e.g., '1987 Constitution, Art. III, Sec. 1'
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_flashcards_filter ON flashcards(category, difficulty);
