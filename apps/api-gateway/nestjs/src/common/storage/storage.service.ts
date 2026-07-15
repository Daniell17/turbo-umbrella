import { Injectable, Logger, BadRequestException } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { createReadStream, promises as fs } from 'fs';
import { dirname, join, resolve } from 'path';
import { randomUUID } from 'crypto';
import { Readable } from 'stream';

export interface StoredObject {
  key: string;
  path: string;
  size: number;
  contentType?: string;
}

/**
 * Object storage abstraction.
 * Default: local filesystem under STORAGE_LOCAL_PATH (or ./storage).
 * When S3_BUCKET + (S3_ENDPOINT | AWS_REGION) are set, S3 mode is
 * documented via getSignedUrl / upload — implement with @aws-sdk/client-s3
 * when that dependency is added. Until then, S3 calls throw a clear error.
 */
@Injectable()
export class StorageService {
  private readonly logger = new Logger(StorageService.name);
  private readonly localRoot: string;
  private readonly s3Configured: boolean;

  constructor(private readonly config: ConfigService) {
    this.localRoot = resolve(
      this.config.get<string>('STORAGE_LOCAL_PATH') ||
        process.env.STORAGE_LOCAL_PATH ||
        this.config.get<string>('upload.uploadDir') ||
        process.env.UPLOAD_DIR ||
        join(process.cwd(), 'uploads'),
    );

    const bucket =
      this.config.get<string>('S3_BUCKET') || process.env.S3_BUCKET;
    const endpoint =
      this.config.get<string>('S3_ENDPOINT') || process.env.S3_ENDPOINT;
    const region =
      this.config.get<string>('AWS_REGION') || process.env.AWS_REGION;
    this.s3Configured = Boolean(bucket && (endpoint || region));
  }

  isS3Mode(): boolean {
    return this.s3Configured;
  }

  async upload(
    data: Buffer | Readable,
    options?: { key?: string; contentType?: string; folder?: string },
  ): Promise<StoredObject> {
    if (this.s3Configured) {
      throw new BadRequestException(
        'S3 storage is configured (S3_BUCKET set) but @aws-sdk/client-s3 is not wired yet. ' +
          'Unset S3_BUCKET to use local filesystem, or implement S3 upload in StorageService.',
      );
    }

    const key =
      options?.key ||
      join(options?.folder || 'uploads', `${randomUUID()}`);
    const abs = join(this.localRoot, key);
    await fs.mkdir(dirname(abs), { recursive: true });

    if (Buffer.isBuffer(data)) {
      await fs.writeFile(abs, data);
    } else {
      const chunks: Buffer[] = [];
      for await (const chunk of data) {
        chunks.push(Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk));
      }
      await fs.writeFile(abs, Buffer.concat(chunks));
    }

    const stat = await fs.stat(abs);
    this.logger.debug(`Stored object locally: ${key} (${stat.size} bytes)`);
    return {
      key,
      path: abs,
      size: stat.size,
      contentType: options?.contentType,
    };
  }

  async getSignedUrl(
    key: string,
    _expiresInSeconds = 3600,
  ): Promise<string> {
    if (this.s3Configured) {
      throw new BadRequestException(
        'S3 getSignedUrl requires @aws-sdk/client-s3. Unset S3_BUCKET for local paths.',
      );
    }
    // Local mode: return a file:// URL (callers should prefer getLocalPath)
    const abs = join(this.localRoot, key);
    return `file://${abs}`;
  }

  getLocalPath(key: string): string {
    return join(this.localRoot, key);
  }

  createReadStream(key: string): Readable {
    return createReadStream(this.getLocalPath(key));
  }

  async delete(key: string): Promise<void> {
    if (this.s3Configured) {
      throw new BadRequestException(
        'S3 delete requires @aws-sdk/client-s3. Unset S3_BUCKET for local deletes.',
      );
    }
    try {
      await fs.unlink(join(this.localRoot, key));
    } catch (err: any) {
      if (err?.code !== 'ENOENT') throw err;
    }
  }
}
