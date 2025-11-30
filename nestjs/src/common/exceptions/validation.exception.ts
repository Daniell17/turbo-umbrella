import { HttpException, HttpStatus } from '@nestjs/common';

export class ValidationException extends HttpException {
  constructor(
    public readonly errors: Record<string, string[]>,
    message: string = 'Validation failed',
  ) {
    super(
      {
        message,
        errors,
        statusCode: HttpStatus.BAD_REQUEST,
      },
      HttpStatus.BAD_REQUEST,
    );
  }
}

