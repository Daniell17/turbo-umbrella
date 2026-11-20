import { ArgumentsHost, Catch, ExceptionFilter, ServiceUnavailableException } from '@nestjs/common';
import { Prisma } from '@prisma/client';
import { Response } from 'express';
import { teamPersistenceException } from './team-persistence.error';

@Catch(Prisma.PrismaClientKnownRequestError, Prisma.PrismaClientValidationError)
export class TeamPersistenceExceptionFilter implements ExceptionFilter {
  catch(exception: unknown, host: ArgumentsHost) {
    const mapped =
      teamPersistenceException(exception) ??
      new ServiceUnavailableException('Team data is temporarily unavailable');
    const response = host.switchToHttp().getResponse<Response>();
    const body = mapped.getResponse();
    const message =
      typeof body === 'string'
        ? body
        : (body as { message?: string }).message ?? mapped.message;
    response.status(mapped.getStatus()).json({
      statusCode: mapped.getStatus(),
      message,
      error: mapped.name.replace(/Exception$/, ''),
    });
  }
}
