// Gemeinsamer Zustand der Oberfläche.
//
// Das Programm meldet jede Änderung sofort über eine offene Verbindung (/api/events), auch wenn
// mit dem Pedal oder im Programmfenster gestempelt wurde. So wechseln Favicon und Titel auch in
// einem Tab, der gerade im Hintergrund liegt: Zeitgeber bremst der Browser dort auf etwa einmal
// pro Minute, eintreffende Meldungen nicht. Zur Sicherheit fragt die Seite zusätzlich alle paar
// Sekunden nach dem Stand.

import { api } from './api.js';
import { language, t } from './i18n.js';

const POLL_VISIBLE_MS = 2000;
const POLL_HIDDEN_MS = 10000;

export const store = {
  status: null, // Antwort von /api/status
  projects: [], // alle Projekte, auch archivierte
  employers: { employers: [], general: null }, // Arbeitgeber und der Arbeitgeber von «Allgemein»
  online: true,
  // Unterschied zwischen der Uhr des Programms und der Uhr dieser Seite, in Millisekunden.
  clockOffset: 0,
};

const listeners = { status: new Set(), data: new Set(), tick: new Set(), online: new Set() };

/** Meldet eine Funktion für ein Ereignis an. Gibt eine Funktion zum Abmelden zurück. */
export function on(event, callback) {
  listeners[event].add(callback);
  return () => listeners[event].delete(callback);
}

function emit(event) {
  for (const callback of [...listeners[event]]) {
    try {
      callback();
    } catch (error) {
      console.error(error);
    }
  }
}

/** Die aktuelle Zeit nach der Uhr des Programms. */
export function now() {
  return Date.now() + store.clockOffset;
}

/** Sekunden, die der laufende Abschnitt schon dauert (0, wenn keiner läuft). */
export function runningSeconds() {
  const running = store.status && store.status.running;
  if (!running) return 0;
  return Math.max(0, (now() - Date.parse(running.start)) / 1000);
}

/** Heute gearbeitete Sekunden, laufender Abschnitt eingerechnet und sekundengenau weitergezählt. */
export function todaySeconds() {
  if (!store.status) return 0;
  const sinceStatus = store.status.running ? (now() - Date.parse(store.status.now)) / 1000 : 0;
  return store.status.today.seconds + Math.max(0, sinceStatus);
}

let lastRev = null;
let applyCount = 0;
let newest = { session: null, rev: -1 };

/**
 * Übernimmt einen neuen Stand, z. B. die Antwort auf «Einstempeln».
 *
 * Haben sich Daten geändert, werden zuerst die Projekte neu geholt. Erst danach
 * erfahren die Ansichten davon; so sehen sie nie einen Stand, zu dem ihnen das
 * Projekt noch fehlt.
 */
/**
 * Wurde die Sprache gewechselt (hier, in einem anderen Tab oder von Hand in config.json), lädt die
 * Seite neu und holt ihre Texte in der neuen Sprache. Pro Sprache geschieht das höchstens einmal
 * in Folge: Fehlt die Sprachdatei, bleibt die Seite stehen, statt sich endlos neu zu laden.
 */
const RELOAD_MARK = 'pyt-language-reload';

function followLanguage(wanted) {
  if (typeof wanted !== 'string') return false;
  let tried = null;
  try {
    tried = window.sessionStorage.getItem(RELOAD_MARK);
    if (wanted === language()) {
      if (tried !== null) window.sessionStorage.removeItem(RELOAD_MARK);
      return false;
    }
    if (tried === wanted) return false;
    window.sessionStorage.setItem(RELOAD_MARK, wanted);
  } catch {
    // Kein Sitzungsspeicher: lieber die alte Sprache behalten als sich womöglich endlos neu zu laden.
    return false;
  }
  window.location.reload();
  return true;
}

export async function applyStatus(status) {
  if (followLanguage(status.language)) return;
  // Eine Antwort kann von einer neueren überholt werden (etwa eine Abfrage, die kurz vor einem
  // Klick losging). Ein solcher veralteter Stand wird verworfen.
  if (status.session === newest.session && status.rev < newest.rev) return;
  newest = { session: status.session, rev: status.rev };
  applyCount += 1;
  const turn = applyCount;
  const receivedAt = Date.now();
  const changed = `${status.session}:${status.rev}` !== lastRev;
  let projects = null;
  let employers = null;
  if (changed) {
    try {
      [{ projects }, employers] = await Promise.all([api.get('/api/projects'), api.get('/api/employers')]);
    } catch (error) {
      if (!error.offline) console.error(error);
    }
    if (turn !== applyCount) return; // Inzwischen ist ein neuerer Stand eingetroffen.
  }
  if (projects) store.projects = projects;
  if (employers) store.employers = employers;
  store.status = status;
  // Das Programm meldet die Zeit auf ganze Sekunden abgerundet; im Mittel ist es eine halbe Sekunde später.
  store.clockOffset = Date.parse(status.now) + 500 - receivedAt;
  lastRev = `${status.session}:${status.rev}`;
  emit('status');
  if (changed) emit('data');
}

function setOnline(value) {
  if (store.online !== value) {
    store.online = value;
    emit('online');
  }
}

export async function refreshStatus() {
  try {
    await applyStatus(await api.get('/api/status'));
    setOnline(true);
  } catch (error) {
    if (error.offline) setOnline(false);
    else console.error(error);
  }
}

let pollTimer = null;

function schedulePoll() {
  clearTimeout(pollTimer);
  const delay = document.visibilityState === 'visible' ? POLL_VISIBLE_MS : POLL_HIDDEN_MS;
  pollTimer = setTimeout(async () => {
    await refreshStatus();
    schedulePoll();
  }, delay);
}

// ----------------------------------------------------------------------
// Sofortmeldungen
// ----------------------------------------------------------------------

// Browser erlauben nur wenige gleichzeitige Verbindungen zu einer Adresse. Darum hält nur ein Tab
// die offene Verbindung (wer die Sperre «pyt-events» hat) und gibt jede Meldung über einen
// Rundfunkkanal an die übrigen Tabs weiter. Schliesst dieser Tab, übernimmt ein anderer.
const EVENTS_RETRY_MS = 10000;
let changeChannel = null;

/** Hält die offene Verbindung, solange dieser Tab lebt. Das Versprechen erfüllt sich erst beim Aufgeben. */
function holdConnection() {
  return new Promise((release) => {
    const source = new EventSource('/api/events');
    source.addEventListener('changed', () => {
      refreshStatus();
      if (changeChannel) changeChannel.postMessage('changed');
    });
    source.addEventListener('error', () => {
      // Läuft PYT gerade nicht, verbindet sich der Browser von selbst neu. Erst wenn er aufgibt
      // (zum Beispiel weil zu viele Tabs offen sind), die Sperre freigeben und später neu versuchen.
      if (source.readyState === EventSource.CLOSED) {
        release();
        setTimeout(requestConnection, EVENTS_RETRY_MS);
      }
    });
  });
}

function requestConnection() {
  if (navigator.locks && typeof navigator.locks.request === 'function') {
    navigator.locks.request('pyt-events', holdConnection).catch((error) => console.error(error));
  } else {
    holdConnection();
  }
}

function listenForChanges() {
  if (typeof EventSource !== 'function') return; // dann bleibt es beim regelmässigen Nachfragen
  if (typeof BroadcastChannel === 'function') {
    changeChannel = new BroadcastChannel('pyt-events');
    changeChannel.addEventListener('message', () => refreshStatus());
  }
  requestConnection();
}

export async function startPolling() {
  await refreshStatus();
  schedulePoll();
  listenForChanges();
  setInterval(() => emit('tick'), 250);
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible') refreshStatus();
    schedulePoll();
  });
}

// ----------------------------------------------------------------------
// Projekte
// ----------------------------------------------------------------------

// Vorgabefarben für Projekte: je eine Stufe für die helle und die dunkle Darstellung.
// Die Reihenfolge ist auf Unterscheidbarkeit bei Farbsehschwäche geprüft.
export const PALETTE = [
  { light: '#257de0', dark: '#338ced' },
  { light: '#f47230', dark: '#e76624' },
  { light: '#00b894', dark: '#00a888' },
  { light: '#f2a600', dark: '#d28e05' },
  { light: '#ee7fac', dark: '#e24d8b' },
  { light: '#008a17', dark: '#0aac23' },
  { light: '#6a4ce2', dark: '#9887ef' },
  { light: '#ec4647', dark: '#eb6263' },
];

const GENERAL_COLOR = { light: '#7b819c', dark: '#9499b5' };
const darkQuery = window.matchMedia('(prefers-color-scheme: dark)');
// Wechselt das System zwischen hell und dunkel, werden die Projektfarben neu gezeichnet.
darkQuery.addEventListener('change', () => emit('data'));

/** Die Farbe, in der ein Projekt gezeichnet wird, passend zur hellen oder dunklen Darstellung. */
export function displayColor(color) {
  if (!color) return darkQuery.matches ? GENERAL_COLOR.dark : GENERAL_COLOR.light;
  const known = PALETTE.find((entry) => entry.light === color.toLowerCase());
  return known && darkQuery.matches ? known.dark : color;
}

/** Name und Farbe zu einer Projektkennung. null bedeutet «Allgemein». */
export function projectInfo(projectId) {
  if (projectId === null || projectId === undefined) {
    return { id: null, name: t('project.general'), color: displayColor(null), archived: false, known: true };
  }
  const project = store.projects.find((item) => item.id === projectId);
  if (!project) {
    return { id: projectId, name: t('project.unknown'), color: displayColor(null), archived: false, known: false };
  }
  return { ...project, color: displayColor(project.color), known: true };
}

export function activeProjects() {
  return store.projects.filter((project) => !project.archived);
}

/** Name eines Arbeitgebers; ohne Arbeitgeber (null) der Text für «ohne». */
export function employerName(employerId) {
  const found = store.employers.employers.find((item) => item.id === employerId);
  return found ? found.name : t('employer.none');
}
