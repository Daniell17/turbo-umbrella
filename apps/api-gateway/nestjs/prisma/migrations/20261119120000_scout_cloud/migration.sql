-- Open-data shortlist, scouting reports and scout notes (account-backed).

CREATE TABLE IF NOT EXISTS "open_data_shortlist_items" (
  "id" UUID NOT NULL,
  "user_id" UUID NOT NULL,
  "set_key" TEXT NOT NULL,
  "player_id" INTEGER NOT NULL,
  "name" TEXT NOT NULL,
  "team" TEXT NOT NULL,
  "position_group" TEXT NOT NULL,
  "note" TEXT,
  "added_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "updated_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT "open_data_shortlist_items_pkey" PRIMARY KEY ("id")
);

CREATE UNIQUE INDEX IF NOT EXISTS "open_data_shortlist_items_user_id_set_key_player_id_key"
  ON "open_data_shortlist_items"("user_id", "set_key", "player_id");
CREATE INDEX IF NOT EXISTS "open_data_shortlist_items_user_id_idx"
  ON "open_data_shortlist_items"("user_id");

CREATE TABLE IF NOT EXISTS "scouting_reports" (
  "id" UUID NOT NULL,
  "user_id" UUID NOT NULL,
  "player_id" INTEGER NOT NULL,
  "data_set" TEXT NOT NULL,
  "player_name" TEXT NOT NULL,
  "team" TEXT,
  "position" TEXT,
  "overall" INTEGER NOT NULL,
  "potential" INTEGER,
  "ratings" JSONB NOT NULL,
  "recommendation" TEXT NOT NULL,
  "strengths" TEXT,
  "weaknesses" TEXT,
  "notes" TEXT,
  "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "updated_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT "scouting_reports_pkey" PRIMARY KEY ("id")
);

CREATE INDEX IF NOT EXISTS "scouting_reports_user_id_data_set_player_id_idx"
  ON "scouting_reports"("user_id", "data_set", "player_id");

CREATE TABLE IF NOT EXISTS "scout_notes" (
  "id" UUID NOT NULL,
  "user_id" UUID NOT NULL,
  "scope" TEXT NOT NULL,
  "ref_key" TEXT NOT NULL,
  "body" TEXT NOT NULL,
  "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "updated_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT "scout_notes_pkey" PRIMARY KEY ("id")
);

CREATE UNIQUE INDEX IF NOT EXISTS "scout_notes_user_id_scope_ref_key_key"
  ON "scout_notes"("user_id", "scope", "ref_key");
CREATE INDEX IF NOT EXISTS "scout_notes_user_id_idx" ON "scout_notes"("user_id");

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'open_data_shortlist_items_user_id_fkey') THEN
    ALTER TABLE "open_data_shortlist_items"
      ADD CONSTRAINT "open_data_shortlist_items_user_id_fkey"
      FOREIGN KEY ("user_id") REFERENCES "users"("id") ON DELETE CASCADE ON UPDATE CASCADE;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'scouting_reports_user_id_fkey') THEN
    ALTER TABLE "scouting_reports"
      ADD CONSTRAINT "scouting_reports_user_id_fkey"
      FOREIGN KEY ("user_id") REFERENCES "users"("id") ON DELETE CASCADE ON UPDATE CASCADE;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'scout_notes_user_id_fkey') THEN
    ALTER TABLE "scout_notes"
      ADD CONSTRAINT "scout_notes_user_id_fkey"
      FOREIGN KEY ("user_id") REFERENCES "users"("id") ON DELETE CASCADE ON UPDATE CASCADE;
  END IF;
END $$;
