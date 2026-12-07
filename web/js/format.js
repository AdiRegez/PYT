// Darstellung von Zeiten, Dauern und Daten (Schweizer Schreibweise).

import { t } from './i18n.js';

const LOCALE = 'de-CH';

const timeFormat = new Intl.DateTimeFormat(LOCALE, { hour: '2-digit', minute: '2-digit', hour12: false });
const longDateFormat = new Intl.DateTimeFormat(LOCALE, { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
const shortDateFormat = new Intl.DateTimeFormat(LOCALE, { day: '2-digit', month: '2-digit', year: 'numeric' });
const weekdayFormat = new Intl.DateTimeFormat(LOCALE, { weekday: 'short' });
const dayMonthFormat = new Intl.DateTimeFormat(LOCALE, { day: 'numeric', month: 'numeric' });
const monthFormat = new Intl.DateTimeFormat(LOCALE, { month: 'long', year: 'numeric' });
const shortMonthFormat = new Intl.DateTimeFormat(LOCALE, { month: 'short', year: '2-digit' });

const pad = (number) => String(number).padStart(2, '0');

/** Dauer als hh:mm:ss, für das Zählwerk. */
export function clockParts(seconds) {
  const total = Math.max(0, Math.floor(seconds));
  return {
    hours: pad(Math.floor(total / 3600)),
    minutes: pad(Math.floor((total % 3600) / 60)),
    seconds: pad(total % 60),
  };
}

/** Dauer als h:mm, z. B. 5:12. */
export function duration(seconds) {
  const total = Math.max(0, Math.floor(seconds));
  return `${Math.floor(total / 3600)}:${pad(Math.floor((total % 3600) / 60))}`;
}

/** Dauer in Worten für Vorlesehilfen und Sätze, z. B. «5 Std. 12 Min.». */
export function durationWords(seconds) {
  const total = Math.max(0, Math.floor(seconds));
  const hours = Math.floor(total / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  if (hours && minutes) return t('duration.hours_minutes', { hours, minutes });
  if (hours) return t('duration.hours', { hours });
  return t('duration.minutes', { minutes });
}

/** Uhrzeit eines gespeicherten Zeitpunkts, z. B. 08:02. */
export function clockTime(iso) {
  return timeFormat.format(new Date(iso));
}

/** Ein Kalenderdatum "JJJJ-MM-TT" als lokales Date-Objekt (Mittag, damit keine Zeitumstellung stört). */
export function dateFromKey(key) {
  const [year, month, day] = key.split('-').map(Number);
  return new Date(year, month - 1, day, 12);
}

/** Lokales Kalenderdatum eines Zeitpunkts als "JJJJ-MM-TT". */
export function dateKey(value) {
  const date = value instanceof Date ? value : new Date(value);
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

export function addDays(key, days) {
  const date = dateFromKey(key);
  date.setDate(date.getDate() + days);
  return dateKey(date);
}

/** Der Montag der Woche, in der das Datum liegt. */
export function weekStart(key) {
  const date = dateFromKey(key);
  const weekday = (date.getDay() + 6) % 7; // Montag = 0
  return addDays(key, -weekday);
}

export function monthStart(key) {
  return `${key.slice(0, 8)}01`;
}

export function monthEnd(key) {
  const date = dateFromKey(monthStart(key));
  date.setMonth(date.getMonth() + 1);
  date.setDate(0);
  return dateKey(date);
}

export const longDate = (key) => longDateFormat.format(dateFromKey(key));
export const shortDate = (key) => shortDateFormat.format(dateFromKey(key));
export const weekday = (key) => weekdayFormat.format(dateFromKey(key)).replace('.', '');
export const dayMonth = (key) => dayMonthFormat.format(dateFromKey(key));
export const monthName = (key) => monthFormat.format(dateFromKey(key));
export const shortMonth = (key) => shortMonthFormat.format(dateFromKey(key));

/** Datum und Uhrzeit eines Zeitpunkts, z. B. «27.11.2026, 08:02». */
export function dateTime(iso) {
  const date = new Date(iso);
  return `${shortDateFormat.format(date)}, ${timeFormat.format(date)}`;
}

/** Wert für ein Zeitfeld (<input type="time">), z. B. "08:02". */
export function timeFieldValue(iso) {
  const date = new Date(iso);
  return `${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

/** Anteil als Prozentzahl, z. B. «46 %». */
export function percent(share) {
  const value = share * 100;
  if (value > 0 && value < 1) return '< 1 %';
  return `${Math.round(value)} %`;
}

/**
 * Kleine, feste Verdrehung für einen Stempel, abgeleitet aus der Kennung des Abschnitts.
 * Derselbe Abschnitt sitzt deshalb immer gleich schief, wie auf einer echten Stempelkarte.
 */
export function stampTilt(id, salt = 0) {
  let hash = salt * 7919;
  for (const char of String(id)) hash = (hash * 31 + char.charCodeAt(0)) % 100003;
  return {
    rotate: ((hash % 17) - 8) / 10, // −0,8° bis +0,8°
    shift: ((hash >> 4) % 3) - 1, // −1 bis +1 Pixel
  };
}
