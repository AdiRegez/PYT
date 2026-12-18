// Einstieg der Weboberfläche: Sprache laden, Stand abfragen, Ansichten wechseln.

import { initNotices } from './components/notices.js';
import { clear } from './dom.js';
import { duration } from './format.js';
import { api } from './api.js';
import { applyStaticTexts, loadLanguage, t } from './i18n.js';
import { on, projectInfo, runningSeconds, startPolling, store } from './store.js';
import * as breaks from './views/breaks.js';
import * as entries from './views/entries.js';
import * as projects from './views/projects.js';
import * as punch from './views/punch.js';
import * as report from './views/report.js';
import * as settings from './views/settings.js';

const VIEWS = {
  stempeln: punch,
  eintraege: entries,
  auswertung: report,
  projekte: projects,
  pausen: breaks,
  einstellungen: settings,
};
const DEFAULT_VIEW = 'stempeln';

const main = document.getElementById('main');
const miniStatus = document.getElementById('mini-status');
const miniLamp = miniStatus.querySelector('.lamp');
const miniText = miniStatus.querySelector('.mini-status__text');
const miniBefore = miniStatus.querySelector('.mini-status__before');
const offlineBar = document.getElementById('offline');
const favicon = document.getElementById('favicon');
const colophon = document.getElementById('colophon');

let unmount = null;
let shownView = null;

function currentRoute() {
  const parts = window.location.hash.replace(/^#\/?/, '').split('/').filter(Boolean);
  const name = Object.prototype.hasOwnProperty.call(VIEWS, parts[0]) ? parts[0] : DEFAULT_VIEW;
  return { name, params: parts.slice(1) };
}

function showView() {
  const { name, params } = currentRoute();
  if (typeof unmount === 'function') unmount();
  clear(main);
  main.className = `view view--${name}`;
  unmount = VIEWS[name].mount(main, params);
  for (const link of document.querySelectorAll('.nav a')) {
    if (link.dataset.view === name) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  }
  // Beim Wechsel der Ansicht (nicht beim Blättern innerhalb) springt der Fokus an den Seitenanfang.
  if (shownView !== null && shownView !== name) main.focus({ preventScroll: false });
  shownView = name;
}

function updateHeader() {
  const status = store.status;
  if (!status) return;
  const running = status.running;
  miniStatus.hidden = false;
  miniStatus.classList.toggle('is-on', Boolean(running));
  miniLamp.classList.toggle('lamp--on', Boolean(running));
  if (running) {
    const seconds = runningSeconds();
    miniText.textContent = duration(seconds);
    miniBefore.textContent = t('header.status_on', { project: projectInfo(running.project).name });
    document.title = t('header.title_on', { duration: duration(seconds) });
  } else {
    miniText.textContent = t('header.off');
    miniBefore.textContent = '';
    document.title = t('header.title_off');
  }
  const wanted = running ? 'img/favicon-running.svg' : 'img/favicon.svg';
  if (favicon.getAttribute('href') !== wanted) favicon.setAttribute('href', wanted);
}

function updateOffline() {
  offlineBar.hidden = store.online;
}

/**
 * Was das Programm beim Start mitteilt: die eingestellte Sprache und die Verweise auf die Webseite von PYT.
 * Antwortet es nicht, entscheidet die Sprache des Browsers, und die Verweise bleiben weg.
 */
async function startInfo() {
  try {
    const info = await api.get('/api/ping');
    if (info && typeof info.language === 'string') return info;
  } catch (error) {
    console.error(error);
  }
  return { language: /^de(-|$)/i.test(navigator.language || '') ? 'de' : 'en', links: null };
}

/** Die Fusszeile mit den Verweisen auf Webseite, Impressum und Datenschutz. Erst ein Klick öffnet sie im Browser. */
function showColophon(links) {
  if (!links) return;
  for (const anchor of colophon.querySelectorAll('a[data-link]')) {
    const address = links[anchor.dataset.link];
    if (!address) return;
    anchor.href = address;
    // Der Verweis auf die Webseite heisst wie die Webseite selbst.
    if (anchor.dataset.link === 'website') anchor.textContent = new URL(address).host;
  }
  colophon.hidden = false;
}

async function boot() {
  const info = await startInfo();
  try {
    await loadLanguage(info.language);
    applyStaticTexts();
  } catch (error) {
    console.error(error); // Die Seite bleibt mit den eingebauten deutschen Texten benutzbar.
  }
  showColophon(info.links);
  on('status', updateHeader);
  on('data', updateHeader);
  on('tick', updateHeader);
  on('online', updateOffline);
  await startPolling();
  initNotices(document.getElementById('notices'));
  showView();
  window.addEventListener('hashchange', showView);
  updateOffline();
}

boot();
