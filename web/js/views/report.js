// Auswertung: Arbeitszeit pro Projekt, Arbeitgeber und Tag, dazu Pausen und Bewegungspausen.
// Was gezeigt wird, lässt sich mit den Schaltern unter dem Zeitraum ein- und ausblenden.

import { api } from '../api.js';
import { columnChart, rankedBars } from '../components/charts.js';
import { confirmDialog, showError } from '../components/feedback.js';
import { PAUSE_KINDS, pauseIcon, pauseName } from '../components/pausebar.js';
import { clear, h, icon } from '../dom.js';
import {
  addDays, dateKey, dayMonth, duration, longDate, monthEnd, monthName, monthStart, shortDate,
  clockTime, shortMonth, weekStart, weekday,
} from '../format.js';
import { t } from '../i18n.js';
import { employerName, on, projectInfo, store } from '../store.js';

const PRESETS = ['week', 'last_week', 'month', 'last_month', 'custom'];
const DAILY_LIMIT = 62; // bis zu so vielen Tagen eine Säule pro Tag, darüber eine pro Monat

const SECTIONS = ['projects', 'employers', 'days', 'pauses', 'moves'];
const STORAGE_KEY = 'pyt-auswertung';

// Die Auswahl bleibt erhalten, solange die Seite offen ist. Welche Teile gezeigt werden, merkt sich der Browser.
const memory = {
  preset: 'week', from: null, to: null, employer: 'all',
  show: { projects: true, employers: true, days: true, pauses: true, moves: true },
};
try {
  const saved = JSON.parse(window.localStorage.getItem(STORAGE_KEY) || '{}');
  for (const name of SECTIONS) if (typeof saved[name] === 'boolean') memory.show[name] = saved[name];
} catch {
  // Ohne Speicher gelten die Vorgaben.
}

function remember() {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(memory.show));
  } catch {
    // Dann gilt die Auswahl nur, bis die Seite geschlossen wird.
  }
}

function rangeFor(preset, today) {
  if (preset === 'week') return [weekStart(today), addDays(weekStart(today), 6)];
  if (preset === 'last_week') return [addDays(weekStart(today), -7), addDays(weekStart(today), -1)];
  if (preset === 'month') return [monthStart(today), monthEnd(today)];
  if (preset === 'last_month') {
    const lastDay = addDays(monthStart(today), -1);
    return [monthStart(lastDay), lastDay];
  }
  return [memory.from || weekStart(today), memory.to || today];
}

function perMonth(days) {
  const months = new Map();
  for (const day of days) {
    const key = day.date.slice(0, 7);
    months.set(key, (months.get(key) || 0) + day.seconds);
  }
  return [...months.entries()].map(([key, seconds]) => ({
    key, label: shortMonth(`${key}-01`), sublabel: '', name: monthName(`${key}-01`), seconds,
  }));
}

export function mount(container) {
  const today = store.status ? store.status.today.date : dateKey(new Date());
  let [from, to] = rangeFor(memory.preset, today);
  let lastReport = null;

  const fromField = h('input', { type: 'date', id: 'report-from', value: from });
  const toField = h('input', { type: 'date', id: 'report-to', value: to });
  const custom = h('div', { class: 'toolbar__group', hidden: memory.preset !== 'custom' },
    h('div', { class: 'field field--inline' },
      h('label', { htmlFor: 'report-from' }, t('report.from')), fromField),
    h('div', { class: 'field field--inline' },
      h('label', { htmlFor: 'report-to' }, t('report.to')), toField),
  );
  const presetButtons = PRESETS.map((preset) => h('button', {
    type: 'button', class: 'chip', 'aria-pressed': String(memory.preset === preset),
    onClick: () => choose(preset),
  }, t(`report.preset_${preset}`)));

  // Schalter: welche Teile der Auswertung zu sehen sind
  const sectionButtons = SECTIONS.map((name) => h('button', {
    type: 'button', class: 'chip chip--toggle', 'aria-pressed': String(memory.show[name]),
    onClick: (event) => {
      memory.show[name] = !memory.show[name];
      event.currentTarget.setAttribute('aria-pressed', String(memory.show[name]));
      remember();
      if (lastReport) render(lastReport);
    },
  }, t(`report.show_${name}`)));
  const employerField = h('select', { id: 'report-employer' });
  const employerFilter = h('div', { class: 'field field--inline', hidden: true },
    h('label', { htmlFor: 'report-employer' }, t('report.employer_filter')), employerField);
  employerField.addEventListener('change', () => {
    memory.employer = employerField.value;
    if (lastReport) render(lastReport);
  });

  const results = h('div', { class: 'report sheet' });

  container.append(
    h('h1', { class: 'view-title' }, t('report.title')),
    h('div', { class: 'toolbar', role: 'group', 'aria-label': t('report.range') }, presetButtons, custom),
    h('div', { class: 'toolbar toolbar--filters', role: 'group', 'aria-label': t('report.show') },
      h('span', { class: 'toolbar__label', 'aria-hidden': 'true' }, t('report.show')), sectionButtons, employerFilter),
    results,
  );

  function choose(preset) {
    memory.preset = preset;
    presetButtons.forEach((button, index) => button.setAttribute('aria-pressed', String(PRESETS[index] === preset)));
    custom.hidden = preset !== 'custom';
    [from, to] = rangeFor(preset, today);
    fromField.value = from;
    toField.value = to;
    load();
  }

  function customChanged() {
    if (!fromField.value || !toField.value) return;
    memory.from = fromField.value;
    memory.to = toField.value;
    from = memory.from;
    to = memory.to;
    load();
  }
  fromField.addEventListener('change', customChanged);
  toField.addEventListener('change', customChanged);

  /** Füllt die Auswahl «Arbeitgeber» und gibt den gewählten zurück: 'all', eine Kennung oder 'none'. */
  function syncEmployerFilter(report) {
    const known = store.employers.employers;
    const hasNone = report.employers.some((item) => item.employer === null);
    const options = [['all', t('report.employer_all')], ...known.map((item) => [item.id, item.name])];
    if (hasNone && known.length) options.push(['none', t('employer.none')]);
    if (!options.some(([value]) => value === memory.employer)) memory.employer = 'all';
    employerFilter.hidden = known.length === 0;
    if (document.activeElement !== employerField) {
      employerField.replaceChildren(...options.map(([value, label]) => h('option', {
        value, selected: value === memory.employer,
      }, label)));
    }
    return memory.employer;
  }

  const tile = (label, value, note) => h('div', { class: 'tile' },
    h('dt', null, label), h('dd', null, value, note ? h('small', null, note) : null));

  function pauseList(report) {
    if (!report.pauses.items.length) return null;
    return h('details', { class: 'chart__details' },
      h('summary', null, t('report.pause_list', { count: report.pauses.count })),
      report.pauses.truncated ? h('p', { class: 'field-hint' }, t('report.pause_truncated')) : null,
      h('table', { class: 'plain-table' },
        h('thead', null, h('tr', null,
          h('th', { scope: 'col' }, t('report.day')),
          h('th', { scope: 'col' }, t('report.pause_time')),
          h('th', { scope: 'col', class: 'is-number' }, t('report.duration')),
          h('th', { scope: 'col' }, t('report.pause_kind')),
          h('th', { scope: 'col' }, h('span', { class: 'visually-hidden' }, t('card.actions'))))),
        h('tbody', null, report.pauses.items.map((item) => {
          const select = h('select', { class: 'select--compact', 'aria-label': t('report.pause_kind') },
            PAUSE_KINDS.map((kind) => h('option', { value: kind, selected: kind === item.kind }, pauseName(kind))));
          select.addEventListener('change', async () => {
            try {
              await api.patch(`/api/pauses/${item.id}`, { kind: select.value });
              await load();
            } catch (error) {
              showError(error);
            }
          });
          return h('tr', null,
            h('td', null, shortDate(dateKey(item.start))),
            h('td', null, `${clockTime(item.start)}–${clockTime(item.end)}`),
            h('td', { class: 'is-number' }, duration(item.seconds)),
            h('td', null, select),
            h('td', { class: 'projects__actions' }, h('button', {
              type: 'button', class: 'icon-button icon-button--danger', title: t('report.pause_delete'),
              'aria-label': t('report.pause_delete'),
              onClick: async () => {
                const confirmed = await confirmDialog({
                  title: t('report.pause_delete_title'), text: t('report.pause_delete_text'),
                  confirmLabel: t('action.delete'),
                });
                if (!confirmed) return;
                try {
                  await api.del(`/api/pauses/${item.id}`);
                  await load();
                } catch (error) {
                  showError(error);
                }
              },
            }, icon('trash'))));
        }))));
  }

  function render(report) {
    lastReport = report;
    const chosen = syncEmployerFilter(report);
    const employerId = chosen === 'none' ? null : chosen;
    const filtered = chosen !== 'all';
    const show = memory.show;
    clear(results);

    // Arbeitszeit, auf den gewählten Arbeitgeber eingeschränkt
    const daySeconds = (day) => (filtered
      ? (day.employers.find((item) => item.employer === employerId) || { seconds: 0 }).seconds
      : day.seconds);
    const total = report.days.reduce((sum, day) => sum + daySeconds(day), 0);
    const projects = report.projects.filter((item) => !filtered || item.employer === employerId);
    const withTarget = report.employers.filter((item) => item.target_seconds > 0 && (!filtered || item.employer === employerId));
    const met = withTarget.reduce((sum, item) => sum + item.days_met, 0);
    const worked = withTarget.reduce((sum, item) => sum + item.days_worked, 0);

    results.append(
      h('p', { class: 'report__hero' },
        h('span', { class: 'hero-figure' }, duration(total)),
        h('span', { class: 'report__hero-text' },
          filtered
            ? t('report.hero_employer', { name: employerName(employerId), from: shortDate(report.from), to: shortDate(report.to) })
            : t(report.count === 1 ? 'report.hero_one' : 'report.hero', {
              count: report.count, from: shortDate(report.from), to: shortDate(report.to),
            }))),
      // Das Wichtigste auf einen Blick; die Einzelheiten stehen in den Teilen darunter.
      h('dl', { class: 'tiles tiles--four' },
        tile(t('report.tile_pauses'), duration(report.pauses.seconds), t('report.tile_pauses_note', { count: report.pauses.count })),
        tile(t('report.tile_moves'), String(report.moves.move_done),
          t('report.tile_moves_note', { skipped: report.moves.move_skipped })),
        withTarget.length
          ? tile(t('report.tile_target'), t('report.tile_target_value', { met, worked }), t('report.tile_target_note'))
          : null),
    );

    const nothing = report.seconds <= 0 && report.pauses.count === 0
      && Object.values(report.moves).every((value) => value === 0);
    if (nothing) {
      results.append(h('p', { class: 'empty' }, t('report.empty')));
      return;
    }

    if (show.projects && projects.length) {
      const rows = projects.map((item) => ({
        ...projectInfo(item.project), seconds: item.seconds, share: total ? item.seconds / total : 0,
        note: !filtered && store.employers.employers.length && item.employer ? employerName(item.employer) : '',
      }));
      results.append(h('section', { class: 'panel', 'aria-labelledby': 'report-projects' },
        h('h2', { id: 'report-projects', class: 'panel__title' }, t('report.by_project')),
        rankedBars(rows)));
    }

    if (show.employers && store.employers.employers.length && !filtered) {
      const rows = report.employers.filter((item) => item.seconds > 0 || item.target_seconds > 0).map((item) => ({
        name: employerName(item.employer), seconds: item.seconds, share: item.share,
        note: item.target_seconds
          ? t('report.employer_target', { target: duration(item.target_seconds), met: item.days_met, worked: item.days_worked })
          : '',
      }));
      if (rows.length) {
        results.append(h('section', { class: 'panel', 'aria-labelledby': 'report-employers' },
          h('h2', { id: 'report-employers', class: 'panel__title' }, t('report.by_employer')),
          rankedBars(rows, t('employer.column'))));
      }
    }

    if (show.days && total > 0) {
      const days = report.days.length <= DAILY_LIMIT;
      const perDay = report.days.map((day) => ({ ...day, seconds: daySeconds(day) }));
      const items = days
        ? perDay.map((day) => ({
          key: day.date,
          label: report.days.length <= 14 ? weekday(day.date) : String(Number(day.date.slice(8))),
          sublabel: report.days.length <= 14 ? dayMonth(day.date) : '',
          name: longDate(day.date),
          seconds: day.seconds,
        }))
        : perMonth(perDay);
      results.append(h('section', { class: 'panel', 'aria-labelledby': 'report-days' },
        h('h2', { id: 'report-days', class: 'panel__title' }, t(days ? 'report.by_day' : 'report.by_month')),
        columnChart(items, {
          title: t(days ? 'report.by_day' : 'report.by_month'),
          firstColumn: t(days ? 'report.day' : 'report.month'),
        })));
    }

    if (show.pauses) {
      const rows = report.pauses.kinds.slice().sort((a, b) => b.seconds - a.seconds).map((item) => ({
        name: pauseName(item.kind), icon: pauseIcon(item.kind, 30), seconds: item.seconds,
        share: report.pauses.seconds ? item.seconds / report.pauses.seconds : 0,
        note: t('report.pause_count', { count: item.count }),
      }));
      results.append(h('section', { class: 'panel', 'aria-labelledby': 'report-pauses' },
        h('h2', { id: 'report-pauses', class: 'panel__title' }, t('report.by_pause')),
        rows.length ? rankedBars(rows, t('report.pause_kind')) : h('p', { class: 'empty' }, t('report.pauses_empty')),
        pauseList(report)));
    }

    if (show.moves) {
      const moves = report.moves;
      const any = Object.values(moves).some((value) => value > 0);
      results.append(h('section', { class: 'panel', 'aria-labelledby': 'report-moves' },
        h('h2', { id: 'report-moves', class: 'panel__title' }, t('report.by_move')),
        any
          ? h('dl', { class: 'tiles tiles--four' },
            tile(t('report.move_done'), String(moves.move_done)),
            tile(t('report.move_skipped'), String(moves.move_skipped)),
            tile(t('report.anchor_done'), String(moves.anchor_done)),
            tile(t('report.anchor_skipped'), String(moves.anchor_skipped)))
          : h('p', { class: 'empty' }, t('report.moves_empty'))));
    }

    results.append(
      h('p', { class: 'report__export' },
        h('a', {
          class: 'button', href: `/api/export.csv?from=${report.from}&to=${report.to}`,
          download: `pyt-export_${report.from}_${report.to}.csv`,
        }, icon('download'), t('report.export')),
        h('span', { class: 'field-hint' }, t('report.export_hint'))),
    );
  }

  async function load() {
    // Die bisherige Auswertung bleibt abgeblendet stehen, bis die neue da ist.
    results.classList.add('is-loading');
    try {
      render(await api.get(`/api/report?from=${from}&to=${to}`));
    } catch (error) {
      if (error.code === 'range_invalid' || error.code === 'range_too_long') {
        clear(results).append(h('p', { class: 'form-error', role: 'alert' }, error.message));
      } else {
        showError(error);
      }
    } finally {
      results.classList.remove('is-loading');
    }
  }

  const unsubscribe = on('data', () => {
    // Nicht neu zeichnen, solange eine Auswahl offen ist.
    if (!(document.activeElement && document.activeElement.tagName === 'SELECT' && results.contains(document.activeElement))) load();
  });
  load();
  return unsubscribe;
}
