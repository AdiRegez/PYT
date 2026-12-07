// Die Stempelkarte eines Tages: alle Abschnitte mit Kommt, Geht, Dauer, Projekt und Kommentar.
//
// Wie bei einer echten Stempeluhr mit Zweifarbenband gibt es zwei Stempelfarben:
// Violett für Zeiten, die die Uhr gestempelt hat, Rot für Zeiten, die von Hand
// eingetragen oder geändert wurden. Zusätzlich steht es als Text dabei.

import { api } from '../api.js';
import { clear, h, icon } from '../dom.js';
import { clockTime, dateKey, duration, longDate, stampTilt } from '../format.js';
import { t } from '../i18n.js';
import { now, projectInfo, refreshStatus, store } from '../store.js';
import { openEntryDialog, runningAsEntry } from './entrydialog.js';
import { confirmDialog, showError } from './feedback.js';

const MAX_PARTS = 5;

function stamp(iso, byHand, entryId, salt) {
  const tilt = stampTilt(entryId, salt);
  return h('span', {
    class: byHand ? 'stamp stamp--hand' : 'stamp',
    style: { '--tilt': `${tilt.rotate}deg`, '--shift': `${tilt.shift}px` },
  }, clockTime(iso));
}

/** Summen pro Projekt für die Übersicht unter der Liste, grösste zuerst. */
function splitByProject(entries) {
  const sums = new Map();
  for (const entry of entries) {
    sums.set(entry.project, (sums.get(entry.project) || 0) + entry.seconds_in_range);
  }
  const parts = [...sums.entries()]
    .map(([project, seconds]) => ({ ...projectInfo(project), seconds }))
    .filter((part) => part.seconds > 0)
    .sort((a, b) => b.seconds - a.seconds);
  if (parts.length <= MAX_PARTS + 1) return parts;
  // Viele kleine Teile werden zusammengefasst; mehr als sechs Farben liest niemand mehr.
  const rest = parts.slice(MAX_PARTS);
  return [
    ...parts.slice(0, MAX_PARTS),
    { id: 'rest', name: t('card.other_projects', { count: rest.length }), color: null, rest: true,
      seconds: rest.reduce((sum, part) => sum + part.seconds, 0) },
  ];
}

/**
 * Erzeugt eine Stempelkarte.
 * render(dateStr, listing) zeichnet sie neu, tick() zählt einen laufenden Abschnitt weiter.
 */
export function createDayCard() {
  const element = h('section', { class: 'timecard' });
  let knownIds = null; // Kennungen der zuletzt gezeigten Abschnitte
  let live = null; // Angaben zum laufenden Abschnitt, damit tick() ihn weiterzählen kann

  async function edit(entry) {
    if (entry.running) await openEntryDialog({ mode: 'running', entry: runningAsEntry() || entry });
    else await openEntryDialog({ mode: 'edit', entry });
  }

  async function remove(entry) {
    const confirmed = await confirmDialog({
      title: t('entry.delete_title'),
      text: t('entry.delete_text', {
        from: clockTime(entry.start), to: clockTime(entry.end), project: projectInfo(entry.project).name,
      }),
      confirmLabel: t('action.delete'),
    });
    if (!confirmed) return;
    try {
      await api.del(`/api/entries/${entry.id}`);
      await refreshStatus();
    } catch (error) {
      showError(error);
    }
  }

  function row(entry, dateStr, isNew, isFound) {
    const info = projectInfo(entry.project);
    const byHand = entry.source === 'manual' || Boolean(entry.edited);
    const startsEarlier = dateKey(entry.start) !== dateStr;
    const endsLater = entry.end && entry.seconds_in_range < entry.seconds && dateKey(entry.end) !== dateStr;
    const longLimit = ((store.status && store.status.long_running_hours) || 10) * 3600;

    const durationCell = h('td', { class: 'timecard__duration' }, duration(entry.seconds));
    if (!entry.running && entry.seconds_in_range < entry.seconds) {
      durationCell.append(h('small', { class: 'timecard__note' },
        t('card.share_of_day', { duration: duration(entry.seconds_in_range) })));
    }
    if (entry.seconds >= longLimit) {
      durationCell.append(h('small', { class: 'timecard__note timecard__note--warn' }, t('card.long')));
    }

    const what = h('td', { class: 'timecard__what' },
      h('span', { class: 'timecard__project' },
        h('span', { class: 'project-name' },
          h('span', { class: 'swatch', style: { '--swatch': info.color }, 'aria-hidden': 'true' }),
          info.name),
        byHand ? h('span', { class: 'timecard__hand' }, icon('hand', 14), t('card.by_hand')) : null),
      entry.comment ? h('span', { class: 'timecard__comment' }, entry.comment) : null,
    );

    const outCell = entry.running
      ? h('td', { class: 'timecard__time' },
        h('span', { class: 'running-mark' }, h('span', { class: 'lamp lamp--on', 'aria-hidden': 'true' }), t('card.running')))
      : h('td', { class: 'timecard__time' },
        stamp(entry.end, byHand, entry.id, 1),
        endsLater ? h('small', { class: 'timecard__note' }, t('card.next_day')) : null);

    const label = `${clockTime(entry.start)}, ${info.name}`;
    return h('tr', {
      class: ['timecard__row', entry.running ? 'is-running' : '', isNew ? 'is-new' : '', isFound ? 'is-found' : '']
        .filter(Boolean).join(' '),
    },
      h('td', { class: 'timecard__time' },
        stamp(entry.start, byHand, entry.id, 0),
        startsEarlier ? h('small', { class: 'timecard__note' }, t('card.previous_day')) : null),
      outCell,
      durationCell,
      what,
      h('td', { class: 'timecard__actions' },
        h('button', {
          type: 'button', class: 'icon-button', title: t('action.edit'),
          'aria-label': t('entry.edit_label', { entry: label }), onClick: () => edit(entry),
        }, icon('edit')),
        entry.running ? null : h('button', {
          type: 'button', class: 'icon-button icon-button--danger', title: t('action.delete'),
          'aria-label': t('entry.delete_label', { entry: label }), onClick: () => remove(entry),
        }, icon('trash')),
      ),
    );
  }

  function summary(entries, total) {
    const parts = splitByProject(entries);
    if (parts.length < 2 || total <= 0) return null;
    const bar = h('div', { class: 'split-bar', 'aria-hidden': 'true' });
    const list = h('ul', { class: 'split-list' });
    for (const part of parts) {
      const color = part.rest ? 'var(--muted-mark)' : part.color;
      bar.append(h('span', {
        class: 'split-bar__part',
        style: { '--swatch': color, 'flex-grow': String(part.seconds) },
      }));
      list.append(h('li', null,
        h('span', { class: 'swatch', style: { '--swatch': color }, 'aria-hidden': 'true' }),
        h('span', { class: 'split-list__name' }, part.name),
        h('span', { class: 'split-list__value' }, duration(part.seconds)),
      ));
    }
    return h('div', { class: 'timecard__summary' },
      h('h3', { class: 'timecard__subhead' }, t('card.by_project')), bar, list);
  }

  /** found: Kennung eines Abschnitts, der hervorgehoben wird (dorthin hat die Suche geführt). */
  function render(dateStr, listing, { today = false, found = null } = {}) {
    const entries = listing.entries;
    const running = entries.find((entry) => entry.running);
    live = running ? { fetchedAt: now(), base: listing.seconds, entrySeconds: running.seconds } : null;

    const ids = new Set(entries.map((entry) => entry.id));
    const previous = knownIds;
    knownIds = ids;

    const total = h('strong', { class: 'timecard__total-value' }, duration(listing.seconds));
    const body = h('tbody');
    for (const entry of entries) {
      body.append(row(entry, dateStr, Boolean(previous) && !previous.has(entry.id), entry.id === found));
    }

    clear(element);
    element.append(
      h('header', { class: 'timecard__head' }, h('h2', { class: 'timecard__date' }, longDate(dateStr))),
    );
    if (entries.length) {
      element.append(h('table', { class: 'timecard__table' },
        h('caption', { class: 'visually-hidden' }, t('card.caption', { date: longDate(dateStr) })),
        h('thead', null, h('tr', null,
          h('th', { scope: 'col' }, t('card.in')),
          h('th', { scope: 'col' }, t('card.out')),
          h('th', { scope: 'col' }, t('card.duration')),
          h('th', { scope: 'col' }, t('card.what')),
          h('th', { scope: 'col' }, h('span', { class: 'visually-hidden' }, t('card.actions'))),
        )),
        body,
        // Die Tagessumme steht wie auf einer Stempelkarte unter der Spalte «Dauer».
        h('tfoot', null, h('tr', { class: 'timecard__sum' },
          h('th', { scope: 'row', colSpan: 2 }, t('card.total')),
          h('td', { class: 'timecard__duration' }, total),
          h('td', { colSpan: 2 }))),
      ));
    } else {
      element.append(h('p', { class: 'timecard__empty' }, t(today ? 'card.empty_today' : 'card.empty')));
    }
    // Die rote Stempelfarbe wird einmal erklärt, wenn sie auf der Karte vorkommt.
    if (entries.some((entry) => entry.source === 'manual' || entry.edited)) {
      element.append(h('p', { class: 'timecard__legend' },
        h('span', { class: 'swatch swatch--red', 'aria-hidden': 'true' }), t('card.by_hand_legend')));
    }
    const split = summary(entries, listing.seconds);
    if (split) element.append(split);
    element.append(h('div', { class: 'timecard__foot' },
      h('button', {
        type: 'button', class: 'button',
        onClick: () => openEntryDialog({ mode: 'create', date: dateStr }),
      }, icon('plus'), t('entry.add')),
    ));

  }

  /** Zählt Dauer und Tagessumme eines laufenden Abschnitts weiter, ohne die Karte neu zu zeichnen. */
  function tick() {
    if (!live) return;
    const elapsed = Math.max(0, (now() - live.fetchedAt) / 1000);
    const totalCell = element.querySelector('.timecard__total-value');
    const runningCell = element.querySelector('.timecard__row.is-running .timecard__duration');
    if (totalCell) totalCell.textContent = duration(live.base + elapsed);
    if (runningCell && runningCell.firstChild) {
      runningCell.firstChild.textContent = duration(live.entrySeconds + elapsed);
    }
  }

  return { element, render, tick };
}
