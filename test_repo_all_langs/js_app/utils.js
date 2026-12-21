export default class Logger {
  log(message) {
    console.log(`[LOG] ${message}`);
  }
}

export function formatUser(user) {
  return `${user.name} <${user.email}>`;
}

export const sanitizeInput = (raw) => {
  return String(raw || '').trim();
};
