-- Private tag datasets (match meta + events) for signed-in users and their organizations.

CREATE TABLE IF NOT EXISTS "tag_datasets" (
  "id" UUID NOT NULL,
  "user_id" UUID NOT NULL,
  "organization_id" UUID,
  "name" TEXT NOT NULL,
  "schema_version" TEXT NOT NULL DEFAULT 'pitchside.tag-dataset.v1',
  "payload" JSONB NOT NULL,
  "event_count" INTEGER NOT NULL,
  "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT "tag_datasets_pkey" PRIMARY KEY ("id")
);

CREATE INDEX IF NOT EXISTS "tag_datasets_user_id_created_at_idx"
  ON "tag_datasets"("user_id", "created_at");
CREATE INDEX IF NOT EXISTS "tag_datasets_organization_id_idx"
  ON "tag_datasets"("organization_id");

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'tag_datasets_user_id_fkey') THEN
    ALTER TABLE "tag_datasets"
      ADD CONSTRAINT "tag_datasets_user_id_fkey"
      FOREIGN KEY ("user_id") REFERENCES "users"("id") ON DELETE CASCADE ON UPDATE CASCADE;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'tag_datasets_organization_id_fkey') THEN
    ALTER TABLE "tag_datasets"
      ADD CONSTRAINT "tag_datasets_organization_id_fkey"
      FOREIGN KEY ("organization_id") REFERENCES "organizations"("id") ON DELETE SET NULL ON UPDATE CASCADE;
  END IF;
END $$;
