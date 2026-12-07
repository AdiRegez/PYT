// Zwei schlichte Diagramme, ohne Fremdbibliothek.
//
// Beide zeigen eine einzige Messgrösse (Zeit) und verwenden deshalb eine einzige
// Farbe. Jeder Wert ist auch ohne Maus lesbar: als Zahl in der Zeile oder in der
// Tabelle unter dem Diagramm.

import { h } from '../dom.js';
import { duration, durationWords, percent } from '../format.js';
import { t } from '../i18n.js';

const MAX_TICKS = 4;
const STEPS_MINUTES = [15, 30, 60, 120, 180, 240, 360, 480, 720, 1440];

/** Wählt eine runde Skala: Schrittweite und oberes Ende in Sekunden. */
function scaleFor(maxSeconds) {
  const maxMinutes = Math.max(1, maxSeconds / 60);
  const step = STEPS_MINUTES.find((candidate) => maxMinutes / candidate <= MAX_TICKS)
    || STEPS_MINUTES[STEPS_MINUTES.length - 1];
  const top = Math.max(1, Math.ceil(maxMinutes / step)) * step;
  return { step: step * 60, top: top * 60 };
}

/**
 * Säulendiagramm.
 *
 * items   – [{ key, label, sublabel, name, seconds }]
 *           label/sublabel stehen unter der Säule, name ist die volle Bezeichnung
 * options – selectedKey und onSelect machen die Säulen wählbar (Wochenleiste);
 *           title beschreibt das Diagramm für Vorlesehilfen;
 *           firstColumn ist die Überschrift der ersten Tabellenspalte
 */
export function columnChart(items, options = {}) {
  const { selectedKey = null, onSelect = null, title = '', firstColumn = '' } = options;
  const selectable = typeof onSelect === 'function';
  const maxSeconds = Math.max(0, ...items.map((item) => item.seconds));
  const { step, top } = scaleFor(maxSeconds);
  const maxKey = maxSeconds > 0 ? items.find((item) => item.seconds === maxSeconds).key : null;
  const labelEvery = Math.max(1, Math.ceil(items.length / 14));

  const tooltip = h('div', { class: 'chart__tooltip', hidden: true, 'aria-hidden': 'true' });
  const grid = h('div', { class: 'chart__grid', 'aria-hidden': 'true' });
  for (let value = 0; value <= top; value += step) {
    grid.append(h('div', { class: 'chart__gridline', style: { bottom: `${(value / top) * 100}%` } },
      h('span', { class: 'chart__tick' }, duration(value))));
  }

  const slots = h('div', { class: 'chart__slots' });
  const figure = h('figure', { class: selectable ? 'chart chart--selectable' : 'chart' });
  // Die Säule, die mit der Tabulatortaste erreicht wird: die gewählte, sonst die erste.
  const focusIndex = Math.max(0, items.findIndex((item) => item.key === selectedKey));

  function showTooltip(slot, item) {
    tooltip.replaceChildren(
      h('strong', null, duration(item.seconds)),
      h('span', null, item.name),
    );
    tooltip.hidden = false;
    const slotBox = slot.getBoundingClientRect();
    const figureBox = figure.getBoundingClientRect();
    const bar = slot.querySelector('.chart__bar');
    const barTop = bar.getBoundingClientRect().top - figureBox.top;
    const center = slotBox.left - figureBox.left + slotBox.width / 2;
    const half = tooltip.offsetWidth / 2;
    const left = Math.min(Math.max(center, half + 4), figureBox.width - half - 4);
    tooltip.style.setProperty('left', `${left}px`);
    tooltip.style.setProperty('top', `${Math.max(0, barTop - tooltip.offsetHeight - 8)}px`);
  }

  function hideTooltip() {
    tooltip.hidden = true;
  }

  items.forEach((item, index) => {
    const selected = selectable && item.key === selectedKey;
    const description = `${item.name}: ${durationWords(item.seconds)}`;
    const bar = h('span', {
      class: 'chart__bar', style: { height: `${(item.seconds / top) * 100}%` },
      'data-empty': item.seconds > 0 ? null : '',
    });
    // Nur der höchste Wert wird direkt beschriftet; alle Werte stehen in Tooltip und Tabelle.
    if (item.key === maxKey) bar.append(h('span', { class: 'chart__value' }, duration(item.seconds)));
    const showLabel = index % labelEvery === 0;
    const caption = h('span', { class: 'chart__caption', 'aria-hidden': selectable ? null : 'true' },
      showLabel ? h('span', { class: 'chart__label' }, item.label) : null,
      showLabel && item.sublabel ? h('span', { class: 'chart__sublabel' }, item.sublabel) : null,
      // Wählbare Säulen sind Knöpfe. Ihr Name ist der sichtbare Text, ergänzt um die Dauer.
      selectable && item.key !== maxKey
        ? h('span', { class: 'visually-hidden' }, durationWords(item.seconds)) : null);
    const props = {
      class: selected ? 'chart__slot is-selected' : 'chart__slot',
      'aria-label': selectable ? null : description,
      // Tab erreicht eine Säule, die Pfeiltasten wechseln zur nächsten.
      tabIndex: index === focusIndex ? 0 : -1,
      onPointerenter: (event) => showTooltip(event.currentTarget, item),
      onPointerleave: hideTooltip,
      onFocus: (event) => showTooltip(event.currentTarget, item),
      onBlur: hideTooltip,
      onKeydown: (event) => {
        const move = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
        if (!move) return;
        const next = slots.children[index + move];
        if (next) {
          event.preventDefault();
          next.focus();
        }
      },
    };
    let slot;
    if (selectable) {
      slot = h('button', { ...props, type: 'button', 'aria-pressed': String(selected), onClick: () => onSelect(item.key) },
        h('span', { class: 'chart__column' }, bar), caption);
    } else {
      slot = h('div', { ...props, role: 'img' }, h('span', { class: 'chart__column' }, bar), caption);
    }
    slots.append(slot);
  });

  const table = h('table', { class: 'plain-table' },
    h('thead', null, h('tr', null,
      h('th', { scope: 'col' }, firstColumn),
      h('th', { scope: 'col', class: 'is-number' }, t('report.duration')))),
    h('tbody', null, items.map((item) => h('tr', null,
      h('td', null, item.name),
      h('td', { class: 'is-number' }, duration(item.seconds))))),
  );

  figure.append(
    title ? h('figcaption', { class: 'visually-hidden' }, title) : null,
    h('div', { class: 'chart__plot' }, grid, slots),
    tooltip,
    h('details', { class: 'chart__details' }, h('summary', null, t('report.as_table')), table),
  );
  return figure;
}

/**
 * Rangliste mit Balken: ein Balken pro Zeile, der grösste zuerst.
 * rows – [{ name, color, seconds, share, icon, note }]
 *        icon (ein Element) ersetzt die Farbmarke; note steht klein hinter dem Namen
 * firstColumn – Überschrift der ersten Spalte (Vorgabe: «Projekt»)
 *
 * Die Farbmarke vor dem Namen ist die Projektfarbe aus der übrigen Oberfläche.
 * Die Balken selbst haben alle dieselbe Farbe: Sie zeigen die Menge, nicht das Projekt.
 */
export function rankedBars(rows, firstColumn = '') {
  const maxSeconds = Math.max(1, ...rows.map((row) => row.seconds));
  return h('table', { class: 'ranked' },
    h('thead', { class: 'visually-hidden' }, h('tr', null,
      h('th', { scope: 'col' }, firstColumn || t('report.project')),
      h('th', { scope: 'col' }, t('report.share_bar')),
      h('th', { scope: 'col' }, t('report.duration')),
      h('th', { scope: 'col' }, t('report.share')))),
    h('tbody', null, rows.map((row) => h('tr', null,
      h('th', { scope: 'row', class: 'ranked__name' },
        h('span', { class: 'project-name' },
          row.icon || (row.color
            ? h('span', { class: 'swatch', style: { '--swatch': row.color }, 'aria-hidden': 'true' }) : null),
          row.name,
          row.note ? h('small', { class: 'ranked__note' }, row.note) : null)),
      h('td', { class: 'ranked__bar', 'aria-hidden': 'true' },
        h('span', { class: 'ranked__fill', style: { width: `${(row.seconds / maxSeconds) * 100}%` } })),
      h('td', { class: 'ranked__value' }, duration(row.seconds)),
      h('td', { class: 'ranked__share' }, percent(row.share)),
    ))),
  );
}
