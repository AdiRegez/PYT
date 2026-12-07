// Hinweise, die eine Antwort brauchen: nach unsauberem Programmende, nach dem
// Ruhezustand, wenn ein Abschnitt ungewöhnlich lange läuft, und die Erinnerung
// an eine Bewegungspause oder einen Arbeitsanker.

import { api } from '../api.js';
import { h } from '../dom.js';
import { clockTime, dateKey, dateTime, duration } from '../format.js';
import { t } from '../i18n.js';
import { applyStatus, on, projectInfo, refreshStatus, runningSeconds, store } from '../store.js';
import { openEntryDialog } from './entrydialog.js';
import { showError } from './feedback.js';

export function initNotices(region) {
  let serverNotices = [];
  let acceptedLong = null; // Kennung des laufenden Abschnitts, dessen Länge bestätigt wurde
  let acceptedNoWindow = false;
  let signature = null;

  /** Ende eines Zeitraums: nur die Uhrzeit, wenn es am selben Tag liegt wie der Anfang. */
  const endText = (start, end) => (start && dateKey(start) === dateKey(end) ? clockTime(end) : dateTime(end));

  async function answer(task) {
    try {
      await task();
      await refreshStatus();
      await load();
    } catch (error) {
      showError(error);
    }
  }

  /** Stempelt aus und öffnet den Abschnitt, damit das vergessene Ende eingetragen werden kann. */
  async function stopAndCorrect(running) {
    try {
      applyStatus(await api.post('/api/stop'));
      const listing = await api.get(`/api/entries?from=${dateKey(running.start)}&to=${store.status.today.date}`);
      const entry = listing.entries.find((item) => item.id === running.id);
      if (entry) await openEntryDialog({ mode: 'edit', entry });
    } catch (error) {
      showError(error);
    }
  }

  function notice(text, ...buttons) {
    return h('div', { class: 'notice' }, h('p', { class: 'notice__text' }, text),
      h('div', { class: 'notice__actions' }, buttons));
  }

  const button = (label, onClick, primary = false) => h('button', {
    type: 'button', class: primary ? 'button button--primary' : 'button', onClick,
  }, label);

  /** Beantwortet die Erinnerung. Hat sie inzwischen jemand im Programmfenster beantwortet, ist das kein Fehler. */
  async function reply(reminder, action) {
    try {
      await api.post('/api/health/answer', { id: reminder.id, action });
    } catch (error) {
      if (error.code !== 'reminder_gone') showError(error);
    }
    await refreshStatus();
  }

  /** Die Erinnerung an eine Bewegungspause oder einen Arbeitsanker, wie sie auch das Programmfenster zeigt. */
  function reminderNotice(reminder) {
    const anchor = reminder.kind === 'anchor';
    const text = reminder.text || t('breaks.reminder_generic');
    return h('div', { class: 'notice notice--break' },
      h('img', { class: 'notice__pointer', src: 'img/mascot-point.svg', width: 92, height: 92, alt: '' }),
      h('p', { class: 'notice__text' },
        h('strong', { class: 'notice__title' }, t(anchor ? 'breaks.reminder_anchor' : 'breaks.reminder_move')),
        h('span', { class: 'notice__line' }, text),
        reminder.test ? h('small', { class: 'notice__line' }, t('breaks.reminder_test')) : null),
      h('div', { class: 'notice__actions' },
        button(t(anchor ? 'breaks.anchor_done' : 'breaks.done'), () => reply(reminder, 'done'), true),
        button(t('breaks.later', { minutes: 5 }), () => reply(reminder, 'snooze')),
        button(t('breaks.skip'), () => reply(reminder, 'skip'))));
  }

  function render() {
    const status = store.status;
    const running = status && status.running;
    const limit = status ? status.long_running_hours * 3600 : Infinity;
    const tooLong = Boolean(running) && runningSeconds() >= limit && acceptedLong !== running.id;

    // Nur neu aufbauen, wenn sich etwas geändert hat. Sonst könnte ein Klick ins Leere gehen.
    const noWindow = Boolean(status) && status.window === 'failed' && !acceptedNoWindow;
    const reminder = (status && status.health && status.health.pending) || null;
    const next = JSON.stringify([
      serverNotices.map((item) => item.id), tooLong ? running.id : null, noWindow, reminder ? reminder.id : null,
    ]);
    if (next === signature) return;
    signature = next;

    const items = [];
    if (reminder) items.push(reminderNotice(reminder));
    for (const item of serverNotices) {
      const dismiss = () => answer(() => api.post(`/api/notices/${item.id}/dismiss`));
      if (item.type === 'gap') {
        const seconds = (Date.parse(item.to) - Date.parse(item.from)) / 1000;
        items.push(notice(
          t('notice.gap', { from: dateTime(item.from), to: endText(item.from, item.to), duration: duration(seconds) }),
          button(t('notice.gap_cut'), () => answer(() => api.post(`/api/notices/${item.id}/resolve`, { action: 'cut' })), true),
          button(t('notice.gap_keep'), () => answer(() => api.post(`/api/notices/${item.id}/resolve`, { action: 'keep' }))),
        ));
      } else if (item.type === 'recovered' && item.entry) {
        items.push(notice(
          t('notice.recovered', {
            project: projectInfo(item.project).name,
            start: item.start ? dateTime(item.start) : '?',
            end: endText(item.start, item.end),
          }),
          button(t('notice.show_day'), () => {
            window.location.hash = `#/eintraege/${dateKey(item.start || item.end)}`;
          }),
          button(t('notice.ok'), dismiss, true),
        ));
      } else if (item.type === 'target') {
        // Das Tagessoll ist erreicht: Die Uhrfigur tanzt.
        items.push(h('div', { class: 'notice notice--party' },
          h('img', { class: 'notice__dancer', src: 'img/mascot-dance.svg', width: 92, height: 92, alt: '' }),
          h('p', { class: 'notice__text' },
            h('strong', { class: 'notice__title' }, t('target.notice_title')),
            h('span', { class: 'notice__line' },
              t('target.notice', { name: item.name || '', target: duration(item.target_seconds || 0) }))),
          h('div', { class: 'notice__actions' }, button(t('target.notice_ok'), dismiss, true))));
      } else if (item.type === 'recovered') {
        items.push(notice(t('notice.recovered_discarded'), button(t('notice.ok'), dismiss, true)));
      } else {
        items.push(notice(t('notice.unknown'), button(t('notice.ok'), dismiss, true)));
      }
    }
    if (noWindow) {
      items.push(notice(t('notice.no_window'), button(t('notice.ok'), () => {
        acceptedNoWindow = true;
        render();
      }, true)));
    }
    if (tooLong) {
      items.push(notice(
        t('notice.long', { hours: status.long_running_hours, since: dateTime(running.start) }),
        button(t('notice.long_fix'), () => stopAndCorrect(running), true),
        button(t('notice.long_ok'), () => {
          acceptedLong = running.id;
          render();
        }),
      ));
    }
    region.replaceChildren(...items);
  }

  async function load() {
    try {
      serverNotices = store.status && store.status.notices > 0 ? (await api.get('/api/notices')).notices : [];
    } catch (error) {
      if (!error.offline) console.error(error);
    }
    render();
  }

  on('data', load);
  on('status', render);
  on('tick', render);
  load();
}
