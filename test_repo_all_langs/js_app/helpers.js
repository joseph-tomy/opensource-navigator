// Intentional stem collision with php_app/helpers.php
export function formatTimestamp(ts) {
  return new Date(ts).toISOString();
}

export const buildErrorResponse = (message) => ({ ok: false, message });
