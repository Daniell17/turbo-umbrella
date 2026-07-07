-- Add tags JSON array column for analysis labeling and filtering
ALTER TABLE "analyses" ADD COLUMN IF NOT EXISTS "tags" JSONB NOT NULL DEFAULT '[]';
