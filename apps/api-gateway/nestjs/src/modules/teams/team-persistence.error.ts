import {
  BadRequestException,
  ConflictException,
  HttpException,
  NotFoundException,
  ServiceUnavailableException,
} from '@nestjs/common';
import { Prisma } from '@prisma/client';

/** Map Prisma failures to a status and message instead of an opaque 500. */
export function teamPersistenceException(error: unknown): HttpException | null {
  if (error instanceof Prisma.PrismaClientValidationError) {
    return new BadRequestException('Team id must be a UUID');
  }
  if (!(error instanceof Prisma.PrismaClientKnownRequestError)) return null;

  switch (error.code) {
    case 'P2025':
      return new NotFoundException('Team not found');
    case 'P2002':
      return new ConflictException('Team name already exists');
    case 'P2023':
      return new BadRequestException('Team id must be a UUID');
    case 'P2003':
      return new BadRequestException('A related team record is missing');
    default:
      return new ServiceUnavailableException('Team data is temporarily unavailable');
  }
}
