import {
  CallHandler,
  ExecutionContext,
  Injectable,
  NestInterceptor,
  PayloadTooLargeException,
  UnsupportedMediaTypeException,
} from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { Observable, from } from 'rxjs';
import { switchMap } from 'rxjs/operators';
import multer from 'multer';
import { parseMaxFileSize } from '../../common/upload/upload.config';

@Injectable()
export class AnalysisUploadInterceptor implements NestInterceptor {
  private readonly upload: multer.Multer;

  constructor(configService: ConfigService) {
    const maxFileSize = parseMaxFileSize(configService.get<string>('upload.maxFileSize'));
    const allowedMimeTypes = new Set(
      (configService.get<string[]>('upload.allowedMimeTypes') ?? []).map((type) =>
        type.trim().toLowerCase(),
      ),
    );

    this.upload = multer({
      storage: multer.memoryStorage(),
      limits: { fileSize: maxFileSize },
      fileFilter: (_req, file, callback: (error: Error | null, acceptFile: boolean) => void) => {
        const mime = (file.mimetype ?? '').toLowerCase();
        if (!allowedMimeTypes.has(mime)) {
          callback(
            new UnsupportedMediaTypeException(
              `Unsupported video type "${file.mimetype}". Allowed: ${[...allowedMimeTypes].join(', ')}`,
            ),
            false,
          );
          return;
        }
        callback(null, true);
      },
    });
  }

  intercept(context: ExecutionContext, next: CallHandler): Observable<unknown> {
    const req = context.switchToHttp().getRequest();
    const res = context.switchToHttp().getResponse();

    return from(
      new Promise<void>((resolve, reject) => {
        this.upload.single('video')(req, res, (error: unknown) => {
          if (!error) {
            resolve();
            return;
          }

          const multerError = error as { code?: string; message?: string };
          if (multerError.code === 'LIMIT_FILE_SIZE') {
            reject(
              new PayloadTooLargeException(
                'Video file exceeds the maximum allowed upload size',
              ),
            );
            return;
          }

          reject(error);
        });
      }),
    ).pipe(switchMap(() => next.handle()));
  }
}
