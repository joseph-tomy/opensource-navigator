const fs = require('fs');

export const loadConfig = () => {
  if (!fs.existsSync('config.json')) {
    return { env: 'development' };
  }
  return JSON.parse(fs.readFileSync('config.json', 'utf-8'));
};
