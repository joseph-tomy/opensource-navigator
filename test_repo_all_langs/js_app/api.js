import Logger, { formatUser, sanitizeInput } from './utils';
import './config';
const path = require('path');

export class ApiClient {
  constructor(baseUrl) {
    this.baseUrl = baseUrl;
    this.logger = new Logger();
  }

  describe(user) {
    const clean = sanitizeInput(formatUser(user));
    this.logger.log(clean);
    return path.join(this.baseUrl, clean);
  }
}

export async function fetchUsers(endpoint) {
  const client = new ApiClient(endpoint);
  return client.describe({ name: 'Ada', email: 'ada@example.com' });
}
