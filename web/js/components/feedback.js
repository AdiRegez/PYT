// Kurze Rückmeldungen am unteren Rand und Rückfragen vor dem Löschen.

import { h } from '../dom.js';
import { t } from '../i18n.js';

/** Zeigt eine kurze Meldung. kind: 'ok' oder 'error'. */
export function toast(text, kind = 'ok') {
  const region = document.getElementById('toasts');
  const item = h('div', { class: `toast toast--${kind}` }, text);
  region.append(item);
  const lifetime = kind === 'error' ? 7000 : 2600;
  setTimeout(() => item.remove(), lifetime);
}

/** Zeigt die Meldung eines Fehlers. Ist das Programm nicht erreichbar, übernimmt das der Hinweis oben. */
export function showError(error) {
  if (error && error.offline) return;
  console.error(error);
  toast((error && error.message) || t('error.unknown', { code: '?' }), 'error');
}

/**
 * Fragt nach, bevor etwas gelöscht wird.
 * Gibt ein Versprechen zurück: true bei Bestätigung, sonst false.
 */
export function confirmDialog({ title, text, confirmLabel, danger = true }) {
  return new Promise((resolve) => {
    const cancel = h('button', { type: 'button', class: 'button' }, t('action.cancel'));
    const confirm = h('button', {
      type: 'button', class: danger ? 'button button--danger' : 'button button--primary',
    }, confirmLabel);
    const dialog = h('dialog', { class: 'dialog dialog--small', 'aria-labelledby': 'confirm-title' },
      h('h2', { id: 'confirm-title', class: 'dialog__title' }, title),
      h('p', { class: 'dialog__text' }, text),
      h('div', { class: 'dialog__actions' }, cancel, confirm),
    );
    let answer = false;
    cancel.addEventListener('click', () => dialog.close());
    confirm.addEventListener('click', () => {
      answer = true;
      dialog.close();
    });
    dialog.addEventListener('close', () => {
      dialog.remove();
      resolve(answer);
    });
    document.body.append(dialog);
    dialog.showModal();
    cancel.focus();
  });
}
