import type { User, AuthToken } from './types';
import { Role, isAdmin } from './types';
import { ApiClient } from '../js_app/api';
const crypto = require('crypto');

export class AuthController {
  private client: ApiClient;

  constructor(endpoint: string) {
    this.client = new ApiClient(endpoint);
  }

  authorize(user: User): boolean {
    if (isAdmin(user)) {
      this.client.describe(user);
      return true;
    }
    return user.role === Role.Member;
  }
}

export const createSession = (user: User): AuthToken => {
  const token = crypto.createHash('sha256').update(user.email).digest('hex');
  return { token, expiresAt: Date.now() + 3600_000 };
};
