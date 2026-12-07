// Verbindung zum PYT-Programm auf diesem Computer.
// Es gibt keine anderen Adressen: Alle Anfragen gehen an denselben lokalen Server,
// von dem diese Seite stammt.

import { t } from './i18n.js';

export class ApiError extends Error {
  constructor(status, code, message, params) {
    super(message);
    this.status = status;
    this.code = code;
    this.params = params || {};
  }

  /** Das Programm war nicht erreichbar (beendet oder abgestürzt). */
  get offline() {
    return this.status === 0;
  }
}

async function request(method, path, body) {
  const options = { method, headers: {}, cache: 'no-store' };
  if (method !== 'GET') {
    // Diesen Kopf kann eine fremde Webseite nicht setzen. Der Server verlangt ihn für alle Änderungen.
    options.headers['X-PYT-Request'] = '1';
    options.headers['Content-Type'] = 'application/json';
    options.body = JSON.stringify(body === undefined ? {} : body);
  }
  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new ApiError(0, 'offline', t('offline.text'));
  }
  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }
  if (!response.ok) {
    const problem = (data && data.error) || {};
    throw new ApiError(
      response.status,
      problem.code || 'unknown',
      problem.message || t('error.unknown', { code: response.status }),
      problem.params,
    );
  }
  return data;
}

export const api = {
  get: (path) => request('GET', path),
  post: (path, body) => request('POST', path, body),
  patch: (path, body) => request('PATCH', path, body),
  del: (path) => request('DELETE', path),
};

// Änderungen werden nacheinander geschickt, in der Reihenfolge, in der sie
// ausgelöst wurden. So überholt ein «Ausstempeln» nie den Kommentar, der kurz
// davor getippt wurde.
let chain = Promise.resolve();

export function inOrder(task) {
  const run = chain.then(task, task);
  chain = run.catch(() => {});
  return run;
}
