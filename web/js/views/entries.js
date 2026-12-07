// Einträge: die Stempelkarte eines beliebigen Tages ansehen und korrigieren,
// und alle Abschnitte nach Kommentaren oder Projektnamen durchsuchen.
//
// Adressen dieser Ansicht:
//   #/eintraege                        heute
//   #/eintraege/2026-11-27             ein Tag
//   #/eintraege/2026-11-27/e_ab12cd    ein Tag, ein Abschnitt ist hervorgehoben (von der Suche aus)
//   #/eintraege/suche/zeugnis          Treffer der Suche

import { api } from '../api.js';
import { columnChart } from '../components/charts.js';
import { createDayCard } from '../components/daycard.js';
import { showError } from '../components/feedback.js';
import { clear, h, icon } from '../dom.js';
import {
  addDays, clockTime, dateKey, dayMonth, duration, longDate, shortDate, weekStart, weekday,
} from '../format.js';
import { t } from '../i18n.js';
import { on, projectInfo, store } from '../store.js';

const DATE_SHAPE = /^\d{4}-\d{2}-\d{2}$/;
const SEARCH_ROUTE = 'suche';

// ---------------------------------------------------------------------- Suche

/**
 * Vereinfacht Text so, wie es die Suche im Programm tut: Gross- und Kleinschreibung,
 * Umlaute und Akzente zählen nicht. map[i] nennt zu jedem vereinfachten Zeichen die
 * Stelle im ursprünglichen Text.
 */
function fold(text) {
  let folded = '';
  const map = [];
  for (let index = 0; index < text.length; index += 1) {
    const piece = text[index].normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/ß/g, 'ss');
    for (const char of piece) {
      folded += char;
      map.push(index);
    }
  }
  return { folded, map };
}

/** Zerlegt Text in Stücke und hebt die Stellen hervor, an denen ein Suchwort steht. */
function highlighted(text, words) {
  const { folded, map } = fold(text);
  const ranges = [];
  for (const word of words) {
    let from = folded.indexOf(word);
    while (word && from !== -1) {
      ranges.push([map[from], map[from + word.length - 1] + 1]);
      from = folded.indexOf(word, from + word.length);
    }
  }
  if (!ranges.length) return [text];
  ranges.sort((a, b) => a[0] - b[0]);
  const nodes = [];
  let position = 0;
  for (const [start, end] of ranges) {
    if (end <= position) continue; // liegt ganz in einer schon markierten Stelle
    const begin = Math.max(start, position);
    if (begin > position) nodes.push(text.slice(position, begin));
    nodes.push(h('mark', null, text.slice(begin, end)));
    position = end;
  }
  if (position < text.length) nodes.push(text.slice(position));
  return nodes;
}

function searchForm(value) {
  const field = h('input', {
    type: 'search', id: 'entry-search', value, maxLength: 200, autocomplete: 'off',
    placeholder: t('search.placeholder'),
  });
  const form = h('form', {
    class: 'search', role: 'search', novalidate: true,
    onSubmit: (event) => {
      event.preventDefault();
      const query = field.value.trim();
      if (!query) {
        field.focus();
        return;
      }
      window.location.hash = `#/eintraege/${SEARCH_ROUTE}/${encodeURIComponent(query)}`;
    },
  },
    h('label', { class: 'visually-hidden', htmlFor: 'entry-search' }, t('search.label')),
    field,
    h('button', { type: 'submit', class: 'button' }, icon('search'), t('search.button')));
  return { form, field };
}

function mountSearch(container, query) {
  const { form, field } = searchForm(query);
  const results = h('div', { class: 'sheet', 'aria-live': 'polite' });

  container.append(
    h('h1', { class: 'view-title' }, t('entries.title')),
    h('div', { class: 'toolbar' },
      h('a', { class: 'button', href: '#/eintraege' }, icon('left'), t('search.back')),
      form),
    results,
  );

  function render(found) {
    clear(results);
    const words = fold(found.query).folded.split(/\s+/).filter(Boolean);
    results.append(h('h2', { class: 'panel__title' }, t('search.heading')));
    if (!found.total) {
      results.append(h('p', { class: 'empty' }, t('search.none', { query: found.query })));
      return;
    }
    results.append(
      h('p', { class: 'hits__summary' }, found.total === 1
        ? t('search.results_one', { query: found.query })
        : t('search.results', { count: found.total, query: found.query })),
      h('p', { class: 'field-hint' }, found.truncated
        ? t('search.truncated', { shown: found.entries.length, total: found.total })
        : t('search.hint')),
    );
    let day = null;
    let list = null;
    for (const entry of found.entries) {
      const key = dateKey(entry.start);
      if (key !== day) {
        day = key;
        list = h('ul', { class: 'hits' });
        results.append(h('h3', { class: 'hits__day' }, longDate(key)), list);
      }
      const info = projectInfo(entry.project);
      const span = entry.end
        ? `${clockTime(entry.start)}–${clockTime(entry.end)}`
        : t('search.since', { time: clockTime(entry.start) });
      list.append(h('li', null,
        h('a', { class: 'hit', href: `#/eintraege/${key}/${entry.id}` },
          h('span', { class: 'hit__time' }, span),
          h('span', { class: 'hit__duration' }, duration(entry.seconds)),
          h('span', { class: 'hit__what' },
            h('span', { class: 'project-name' },
              h('span', { class: 'swatch', style: { '--swatch': info.color }, 'aria-hidden': 'true' }),
              h('span', null, highlighted(info.name, words))),
            entry.comment ? h('span', null, highlighted(entry.comment, words)) : null))));
    }
  }

  async function load() {
    if (!query) {
      clear(results).append(h('p', { class: 'empty' }, t('error.search_empty')));
      return;
    }
    try {
      render(await api.get(`/api/search?q=${encodeURIComponent(query)}`));
    } catch (error) {
      if (error.code === 'search_empty' || error.code === 'invalid_input') {
        clear(results).append(h('p', { class: 'form-error', role: 'alert' }, error.message));
      } else {
        showError(error);
      }
    }
  }

  const unsubscribe = on('data', load);
  load();
  field.focus();
  return unsubscribe;
}

// ------------------------------------------------------------------ Tagesansicht

export function mount(container, params) {
  if (params[0] === SEARCH_ROUTE) {
    let query = '';
    try {
      query = decodeURIComponent(params.slice(1).join('/')).trim();
    } catch {
      query = '';
    }
    return mountSearch(container, query);
  }

  const today = () => (store.status ? store.status.today.date : dateKey(new Date()));
  const selected = DATE_SHAPE.test(params[0] || '') && params[0] <= today() ? params[0] : today();
  const monday = weekStart(selected);
  // Kennung des Abschnitts, zu dem die Suche geführt hat.
  const found = /^[A-Za-z0-9_]{1,40}$/.test(params[1] || '') ? params[1] : null;
  let scrolled = false;

  const go = (dateStr) => {
    window.location.hash = `#/eintraege/${dateStr}`;
  };

  const dateField = h('input', {
    type: 'date', id: 'entries-date', value: selected, max: today(),
    onChange: (event) => {
      if (DATE_SHAPE.test(event.target.value)) go(event.target.value);
    },
  });
  const nextButton = h('button', {
    type: 'button', class: 'button', disabled: selected >= today(), onClick: () => go(addDays(selected, 1)),
  }, t('entries.next'), icon('right'));

  const weekHolder = h('div', { class: 'week' });
  const card = createDayCard();

  container.append(
    h('h1', { class: 'view-title' }, t('entries.title')),
    h('div', { class: 'toolbar' },
      h('button', { type: 'button', class: 'button', onClick: () => go(addDays(selected, -1)) },
        icon('left'), t('entries.previous')),
      h('div', { class: 'field field--inline' },
        h('label', { htmlFor: 'entries-date' }, t('entries.date')), dateField),
      nextButton,
      selected !== today()
        ? h('button', { type: 'button', class: 'button', onClick: () => go(today()) }, t('entries.today'))
        : null,
      searchForm('').form,
    ),
    h('section', { class: 'panel', 'aria-labelledby': 'week-title' },
      h('h2', { id: 'week-title', class: 'panel__title' },
        t('entries.week', { from: shortDate(monday), to: shortDate(addDays(monday, 6)) })),
      weekHolder),
    card.element,
  );

  async function load() {
    try {
      const sunday = addDays(monday, 6);
      const [listing, week] = await Promise.all([
        api.get(`/api/entries?from=${selected}&to=${selected}`),
        api.get(`/api/report?from=${monday}&to=${sunday}`),
      ]);
      card.render(selected, listing, { today: selected === today(), found });
      if (found && !scrolled) {
        // Nur beim ersten Zeichnen zum gefundenen Abschnitt rollen. Die Hervorhebung bleibt, bis die Ansicht wechselt.
        scrolled = true;
        const row = card.element.querySelector('.timecard__row.is-found');
        if (row) row.scrollIntoView({ block: 'center' });
      }
      const items = week.days.map((day) => ({
        key: day.date,
        label: weekday(day.date),
        sublabel: dayMonth(day.date),
        name: longDate(day.date),
        seconds: day.seconds,
      }));
      clear(weekHolder).append(columnChart(items, {
        selectedKey: selected,
        onSelect: (key) => {
          if (key <= today()) go(key);
        },
        title: t('entries.week_chart'),
        firstColumn: t('report.day'),
      }));
    } catch (error) {
      showError(error);
    }
  }

  const unsubscribe = [on('data', load), on('tick', () => card.tick())];
  load();
  return () => unsubscribe.forEach((off) => off());
}
