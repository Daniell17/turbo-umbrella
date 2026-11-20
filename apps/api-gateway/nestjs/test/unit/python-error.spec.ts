import { BadGatewayException, BadRequestException, NotFoundException, ServiceUnavailableException } from '@nestjs/common';
import { AxiosError } from 'axios';
import { throwMappedPythonError } from '../../src/shared/integrations/python-client/python-error';
import { Prisma } from '@prisma/client';
import { teamPersistenceException } from '../../src/modules/teams/team-persistence.error';

function axiosErr(status: number, data?: unknown): AxiosError {
  const error = new AxiosError('upstream');
  error.response = { status, data, headers: {}, config: {}, statusText: '' } as AxiosError['response'];
  return error;
}

describe('throwMappedPythonError', () => {
  it('maps simulator failures to clear HTTP errors', () => {
    expect(() => throwMappedPythonError(axiosErr(400, { message: 'home_team is required' }), 'Simulator')).toThrow(
      BadRequestException,
    );
    expect(() => throwMappedPythonError(axiosErr(404, { detail: 'scenario missing' }))).toThrow(NotFoundException);
    expect(() => throwMappedPythonError(axiosErr(401, { message: 'bad token' }))).toThrow(BadGatewayException);
    expect(() => throwMappedPythonError(axiosErr(503))).toThrow(ServiceUnavailableException);
  });

  it('keeps a service-token failure off HTTP 401', () => {
    try {
      throwMappedPythonError(axiosErr(401), 'Simulator');
    } catch (error) {
      expect(error).toBeInstanceOf(BadGatewayException);
      expect((error as BadGatewayException).getStatus()).toBe(502);
      expect((error as BadGatewayException).message).toMatch(/service credentials/);
    }
  });
});

describe('teamPersistenceException', () => {
  it('maps prisma failures away from a bare 500', () => {
    expect(teamPersistenceException(new Prisma.PrismaClientKnownRequestError('missing', { code: 'P2025', clientVersion: 'test' }))?.getStatus()).toBe(404);
    expect(teamPersistenceException(new Prisma.PrismaClientKnownRequestError('dup', { code: 'P2002', clientVersion: 'test' }))?.getStatus()).toBe(409);
    expect(teamPersistenceException(new Prisma.PrismaClientKnownRequestError('uuid', { code: 'P2023', clientVersion: 'test' }))?.getStatus()).toBe(400);
    expect(teamPersistenceException(new Prisma.PrismaClientValidationError('bad uuid', { clientVersion: 'test' }))?.getStatus()).toBe(400);
    expect(teamPersistenceException(new Error('other'))).toBeNull();
  });
});
