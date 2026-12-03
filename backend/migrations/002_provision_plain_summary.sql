-- Added after 001_init.sql. Plain-English section summaries from the BetterGov.PH dataset.
-- Only some sections have one (the dataset covers the first few sections of each Act).
ALTER TABLE law_provisions ADD COLUMN IF NOT EXISTS plain_summary TEXT;
