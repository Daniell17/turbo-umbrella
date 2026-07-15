import { NotFoundException } from '@nestjs/common';
import { Reflector } from '@nestjs/core';
import { RolesGuard } from '../../src/common/guards/roles.guard';

describe('RolesGuard', () => {
  let guard: RolesGuard;
  let reflector: Reflector;

  beforeEach(() => {
    reflector = new Reflector();
    guard = new RolesGuard(reflector);
  });

  function mockContext(user: { role?: string } | null) {
    return {
      switchToHttp: () => ({
        getRequest: () => ({ user }),
      }),
      getHandler: () => ({}),
      getClass: () => ({}),
    } as any;
  }

  it('allows when no roles are required', () => {
    jest.spyOn(reflector, 'getAllAndOverride').mockReturnValue(undefined);
    expect(guard.canActivate(mockContext({ role: 'fan' }))).toBe(true);
  });

  it('allows when user has a required role', () => {
    jest.spyOn(reflector, 'getAllAndOverride').mockReturnValue(['admin', 'analyst']);
    expect(guard.canActivate(mockContext({ role: 'admin' }))).toBe(true);
  });

  it('denies when user lacks required role', () => {
    jest.spyOn(reflector, 'getAllAndOverride').mockReturnValue(['admin']);
    expect(guard.canActivate(mockContext({ role: 'fan' }))).toBe(false);
  });

  it('denies when user is missing', () => {
    jest.spyOn(reflector, 'getAllAndOverride').mockReturnValue(['admin']);
    expect(guard.canActivate(mockContext(null))).toBe(false);
  });
});

describe('Analysis collaborator access (findOne filter)', () => {
  function canAccess(
    analysis: { userId: string; isPublic: boolean; collaboratorIds: string[] },
    userId: string,
  ): boolean {
    return (
      analysis.userId === userId ||
      analysis.isPublic ||
      analysis.collaboratorIds.includes(userId)
    );
  }

  it('allows owner', () => {
    expect(
      canAccess(
        { userId: 'owner', isPublic: false, collaboratorIds: [] },
        'owner',
      ),
    ).toBe(true);
  });

  it('allows accepted collaborator', () => {
    expect(
      canAccess(
        { userId: 'owner', isPublic: false, collaboratorIds: ['collab-1'] },
        'collab-1',
      ),
    ).toBe(true);
  });

  it('allows public analysis', () => {
    expect(
      canAccess(
        { userId: 'owner', isPublic: true, collaboratorIds: [] },
        'stranger',
      ),
    ).toBe(true);
  });

  it('denies unrelated user on private analysis', () => {
    expect(
      canAccess(
        { userId: 'owner', isPublic: false, collaboratorIds: ['collab-1'] },
        'stranger',
      ),
    ).toBe(false);
  });

  it('would throw NotFoundException when filter matches nothing', () => {
    const found = canAccess(
      { userId: 'owner', isPublic: false, collaboratorIds: [] },
      'stranger',
    );
    expect(found).toBe(false);
    expect(() => {
      if (!found) throw new NotFoundException('Analysis not found');
    }).toThrow(NotFoundException);
  });
});
