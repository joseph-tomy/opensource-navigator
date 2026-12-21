import type { User } from './types';
import { AuthController, createSession } from './auth_controller';
import { formatTimestamp } from '../js_app/helpers';

export class SessionService {
  private controller: AuthController;

  constructor(endpoint: string) {
    this.controller = new AuthController(endpoint);
  }

  signIn(user: User): { ok: boolean; issuedAt: string; token?: string } {
    const allowed = this.controller.authorize(user);
    if (!allowed) {
      return { ok: false, issuedAt: formatTimestamp(Date.now()) };
    }
    const session = createSession(user);
    return { ok: true, issuedAt: formatTimestamp(session.expiresAt), token: session.token };
  }
}
