import { EmailService } from '../../src/common/email/email.service';

describe('EmailService', () => {
  const config = {
    get: (key: string) => {
      if (key === 'email.resendApiKey') return '';
      if (key === 'email.smtpUrl') return '';
      if (key === 'email.from') return 'test@example.com';
      return undefined;
    },
  } as any;

  it('reports not configured when no providers set', () => {
    const service = new EmailService(config);
    expect(service.isConfigured()).toBe(false);
  });

  it('skips send when unconfigured', async () => {
    const service = new EmailService(config);
    const result = await service.send({
      to: 'a@b.com',
      subject: 'hi',
      text: 'hello',
    });
    expect(result.sent).toBe(false);
    expect(result.provider).toBe('none');
  });
});

describe('Analysis library access filter', () => {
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

  it('denies stranger on private analysis', () => {
    expect(
      canAccess(
        { userId: 'owner', isPublic: false, collaboratorIds: [] },
        'stranger',
      ),
    ).toBe(false);
  });

  it('allows collaborator on private analysis', () => {
    expect(
      canAccess(
        { userId: 'owner', isPublic: false, collaboratorIds: ['c1'] },
        'c1',
      ),
    ).toBe(true);
  });
});
