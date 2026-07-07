-- CreateTable
CREATE TABLE IF NOT EXISTS "analysis_share_links" (
    "id" UUID NOT NULL,
    "analysis_id" UUID NOT NULL,
    "token" TEXT NOT NULL,
    "created_by" UUID NOT NULL,
    "expires_at" TIMESTAMP(3),
    "revoked_at" TIMESTAMP(3),
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "analysis_share_links_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE UNIQUE INDEX IF NOT EXISTS "analysis_share_links_token_key" ON "analysis_share_links"("token");

-- CreateIndex
CREATE INDEX IF NOT EXISTS "analysis_share_links_token_idx" ON "analysis_share_links"("token");

-- AddForeignKey
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint WHERE conname = 'analysis_share_links_analysis_id_fkey'
    ) THEN
        ALTER TABLE "analysis_share_links"
        ADD CONSTRAINT "analysis_share_links_analysis_id_fkey"
        FOREIGN KEY ("analysis_id") REFERENCES "analyses"("id") ON DELETE CASCADE ON UPDATE CASCADE;
    END IF;
END $$;
