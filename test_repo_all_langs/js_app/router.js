import { ApiClient, fetchUsers } from './api';
import { loadConfig } from './config';
import { formatTimestamp, buildErrorResponse } from './helpers';
import Logger, { formatUser } from './utils';

export class Router {
  constructor() {
    this.config = loadConfig();
    this.logger = new Logger();
    this.client = new ApiClient(this.config.baseUrl || '/api');
  }

  async handle(route, user) {
    if (route === '/users') {
      return fetchUsers(this.config.baseUrl || '/api');
    }
    this.logger.log(`${formatTimestamp(Date.now())} ${formatUser(user)}`);
    return buildErrorResponse('Not found');
  }
}
