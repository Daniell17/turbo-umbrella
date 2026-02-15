import * as crypto from 'crypto';

export class RequestSigningUtil {
  static signRequest(
    method: string,
    path: string,
    body: any,
    secret: string,
    timestamp: number = Date.now(),
  ): string {
    const bodyString = body ? JSON.stringify(body) : '';
    const message = `${method}${path}${bodyString}${timestamp}`;
    return crypto.createHmac('sha256', secret).update(message).digest('hex');
  }

  static verifyRequest(
    method: string,
    path: string,
    body: any,
    signature: string,
    secret: string,
    timestamp: number,
    maxAge: number = 300000,
  ): boolean {
    const now = Date.now();
    if (now - timestamp > maxAge) {
      return false;
    }

    const expectedSignature = this.signRequest(method, path, body, secret, timestamp);
    return crypto.timingSafeEqual(
      Buffer.from(signature),
      Buffer.from(expectedSignature),
    );
  }
}

