// Die Pausensymbole: Kaffee, Essen, Zigarette, Toilette, Telefon und «Sonstiges».
//
// Läuft die Zeit, stempelt ein Klick aus und merkt sich, wofür die Pause ist.
// Ist schon ausgestempelt, legt ein Klick die Art der laufenden Pause fest.
// Festgehalten wird die Pause beim nächsten Einstempeln.

import { api, inOrder } from '../api.js';
import { h } from '../dom.js';
import { clockTime } from '../format.js';
import { t } from '../i18n.js';
import { applyStatus, refreshStatus, store } from '../store.js';
import { showError } from './feedback.js';

export const PAUSE_KINDS = ['coffee', 'meal', 'smoke', 'toilet', 'phone', 'other'];

/** Das gezeichnete Symbol einer Pausenart. Rein dekorativ; den Namen trägt der Knopf oder der Text daneben. */
export function pauseIcon(kind, size = 40) {
  return h('img', {
    class: 'pause-icon', src: `img/pause-${PAUSE_KINDS.includes(kind) ? kind : 'other'}.svg`,
    width: size, height: size, alt: '',
  });
}

export const pauseName = (kind) => t(`pause.kind_${PAUSE_KINDS.includes(kind) ? kind : 'other'}`);

/**
 * Die Reihe der Pausensymbole.
 *
 * options.large  – grosse Knöpfe mit Beschriftung (Ansicht «Pausen»), sonst kleine (Stempeluhr)
 * options.before – wird vor dem Ausstempeln aufgerufen (z. B. um den Kommentar zu sichern)
 */
export function createPauseBar(options = {}) {
  const { large = false, before = null } = options;
  const hint = h('p', { class: 'pausebar__hint', 'aria-live': 'polite' });
  const buttons = new Map();

  async function choose(kind) {
    const status = store.status;
    if (!status) return;
    if (before) before();
    try {
      if (status.running) applyStatus(await inOrder(() => api.post('/api/stop', { pause: kind })));
      else if (status.pause) applyStatus(await inOrder(() => api.post('/api/pause', { kind })));
    } catch (error) {
      showError(error);
      refreshStatus();
    }
  }

  const row = h('div', { class: 'pausebar__row' }, PAUSE_KINDS.map((kind) => {
    const label = h('span', { class: large ? 'pausebar__name' : 'visually-hidden' });
    const button = h('button', { type: 'button', class: 'pausebar__button', onClick: () => choose(kind) },
      pauseIcon(kind, large ? 64 : 46), label);
    buttons.set(kind, { button, label });
    return button;
  }));
  const element = h('div', {
    class: large ? 'pausebar pausebar--large' : 'pausebar', role: 'group', 'aria-label': t('pause.heading'),
  }, row, hint);

  function render() {
    const status = store.status;
    if (!status) return;
    const running = Boolean(status.running);
    const open = status.pause;
    for (const [kind, { button, label }] of buttons) {
      const name = pauseName(kind);
      const current = !running && open && open.kind === kind;
      button.disabled = !running && !open;
      button.classList.toggle('is-current', Boolean(current));
      button.setAttribute('aria-pressed', String(Boolean(current)));
      button.title = running ? t('pause.button_stop', { kind: name }) : name;
      label.textContent = large ? name : button.title;
    }
    if (running) hint.textContent = t('pause.hint_running');
    else if (open) hint.textContent = t('pause.hint_open', { kind: pauseName(open.kind), time: clockTime(open.start) });
    else hint.textContent = t('pause.hint_idle');
  }

  render();
  return { element, render };
}
