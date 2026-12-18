// Die Stempeluhr: Zählwerk, Stempelknopf, Projekttasten, Kommentar und die Karte von heute.

import { api, inOrder } from '../api.js';
import { createDayCard } from '../components/daycard.js';
import { showError } from '../components/feedback.js';
import { createPauseBar, pauseName } from '../components/pausebar.js';
import { clear, h } from '../dom.js';
import { clockParts, clockTime, duration, durationWords } from '../format.js';
import { t } from '../i18n.js';
import {
  activeProjects, applyStatus, now, on, projectInfo, refreshStatus, runningSeconds, store, todaySeconds,
} from '../store.js';

const SAVE_DELAY_MS = 700;

export function mount(container) {
  // ---------------------------------------------------------------- Zählwerk
  const digits = [];
  const digit = () => {
    const element = h('span', { class: 'counter__digit' }, '0');
    digits.push(element);
    return element;
  };
  const counter = h('div', { class: 'counter', role: 'timer' },
    h('span', { class: 'counter__pair' }, digit(), digit()),
    h('span', { class: 'counter__colon', 'aria-hidden': 'true' }),
    h('span', { class: 'counter__pair' }, digit(), digit()),
    h('span', { class: 'counter__colon', 'aria-hidden': 'true' }),
    h('span', { class: 'counter__pair' }, digit(), digit()),
  );
  const todayValue = h('strong', null, '0:00');
  const stateLamp = h('span', { class: 'lamp', 'aria-hidden': 'true' });
  const stateText = h('span');

  // ---------------------------------------------------------- Stempelknopf
  const punchLabel = h('span', { class: 'punch__label' });
  const punchHint = h('span', { class: 'punch__hint' });
  const punchButton = h('button', { type: 'button', class: 'punch', onClick: punch },
    h('span', { class: 'lamp', 'aria-hidden': 'true' }),
    h('span', { class: 'punch__text' }, punchLabel, punchHint));
  const hotkeyHint = h('p', { class: 'machine__hint' });

  // ------------------------------------------------- Pausensymbole und Tagessoll
  const pauseBar = createPauseBar({ before: () => flushComment() });
  const targets = h('div', { class: 'targets', hidden: true });
  let targetsSignature = null;

  // -------------------------------------------------------------- Kommentar
  const commentField = h('textarea', {
    id: 'running-comment', rows: 2, maxLength: 2000, class: 'machine__textarea',
  });
  const commentState = h('span', { class: 'machine__saved', role: 'status' });
  let commentEntry = null; // Kennung des Abschnitts, zu dem der Text im Feld gehört
  let commentDirty = false;
  let commentTimer = null;

  // ----------------------------------------------------------- Projekttasten
  const keys = h('div', { class: 'keys', role: 'group', 'aria-label': t('punch.projects_label') });
  const newProjectField = h('input', {
    type: 'text', id: 'quick-project', maxLength: 60, autocomplete: 'off',
    placeholder: t('punch.new_project_placeholder'),
  });
  const newProjectForm = h('form', { class: 'quick-add', novalidate: true, onSubmit: addProject },
    h('label', { class: 'visually-hidden', htmlFor: 'quick-project' }, t('punch.new_project_label')),
    newProjectField,
    h('button', { type: 'submit', class: 'button' }, t('punch.new_project_button')));

  const machine = h('section', { class: 'machine', 'aria-labelledby': 'machine-title' },
    h('h1', { id: 'machine-title', class: 'visually-hidden' }, t('punch.title')),
    h('div', { class: 'machine__readout' },
      counter,
      h('p', { class: 'machine__today' }, h('span', null, t('punch.today')), todayValue)),
    h('p', { class: 'machine__state', 'aria-live': 'polite' }, stateLamp, stateText),
    targets,
    punchButton,
    hotkeyHint,
    h('div', { class: 'machine__block' },
      h('h2', { class: 'machine__label' }, t('pause.heading')),
      pauseBar.element),
    h('div', { class: 'machine__block' },
      h('label', { class: 'machine__label', htmlFor: 'running-comment' }, t('punch.comment_label')),
      commentField,
      commentState),
    h('div', { class: 'machine__block' },
      h('h2', { class: 'machine__label' }, t('punch.projects_heading')),
      keys,
      newProjectForm),
  );

  const card = createDayCard();
  container.append(h('div', { class: 'punch-layout' }, machine, card.element));

  // ------------------------------------------------------------------ Aktionen

  /** Speichert den Kommentar beim Abschnitt, zu dem er getippt wurde, auch wenn dieser inzwischen beendet ist. */
  async function saveComment(entryId, text) {
    const asEntry = async () => {
      await api.patch(`/api/entries/${entryId}`, { comment: text });
      await refreshStatus();
    };
    try {
      const running = store.status && store.status.running;
      if (running && running.id === entryId) applyStatus(await api.patch('/api/running', { comment: text }));
      else await asEntry();
      commentState.textContent = t('punch.comment_saved');
    } catch (error) {
      if (error.code === 'not_running') {
        // Zwischen Tippen und Speichern wurde ausgestempelt (z. B. mit dem Pedal).
        try {
          await asEntry();
        } catch (second) {
          if (second.code !== 'entry_not_found') showError(second);
        }
      } else if (error.code !== 'entry_not_found') {
        showError(error);
      }
    }
  }

  function flushComment() {
    clearTimeout(commentTimer);
    if (!commentDirty || !commentEntry) return Promise.resolve();
    commentDirty = false;
    const entryId = commentEntry;
    const text = commentField.value;
    return inOrder(() => saveComment(entryId, text));
  }

  commentField.addEventListener('input', () => {
    commentDirty = true;
    commentState.textContent = '';
    clearTimeout(commentTimer);
    commentTimer = setTimeout(flushComment, SAVE_DELAY_MS);
  });
  commentField.addEventListener('blur', flushComment);

  async function send(task) {
    flushComment();
    try {
      applyStatus(await inOrder(task));
    } catch (error) {
      showError(error);
      refreshStatus();
    }
  }

  function punch() {
    const running = store.status && store.status.running;
    if (running) send(() => api.post('/api/stop'));
    else send(() => api.post('/api/start', { project: store.status ? store.status.last_project : null }));
  }

  function startOn(projectId) {
    send(() => api.post('/api/start', { project: projectId }));
  }

  async function addProject(event) {
    event.preventDefault();
    const name = newProjectField.value.trim();
    if (!name) {
      newProjectField.focus();
      return;
    }
    try {
      await api.post('/api/projects', { name });
      newProjectField.value = '';
      await refreshStatus();
    } catch (error) {
      showError(error);
    }
  }

  // ---------------------------------------------------------------- Anzeige

  let keysSignature = null;

  function renderKeys() {
    const status = store.status;
    const runningProject = status && status.running ? status.running.project : undefined;
    const todayBy = new Map(status ? status.today.by_project.map((item) => [item.project, item.seconds]) : []);
    const items = [{ id: null }, ...activeProjects()];
    // Die Tasten werden nur neu aufgebaut, wenn sich wirklich etwas geändert hat.
    // Sonst könnte ein Klick verloren gehen, der genau in den Neuaufbau fällt.
    const signature = JSON.stringify([
      items.map((item) => [item.id, item.name, item.color]),
      runningProject === undefined ? 'aus' : runningProject,
      items.map((item) => (item.id === runningProject ? 'läuft' : Math.floor((todayBy.get(item.id) || 0) / 60))),
      window.matchMedia('(prefers-color-scheme: dark)').matches,
    ]);
    if (signature === keysSignature) return;
    keysSignature = signature;
    const focusedId = document.activeElement && document.activeElement.closest('.key')
      ? document.activeElement.closest('.key').dataset.project : null;
    clear(keys);
    for (const item of items) {
      const info = projectInfo(item.id);
      const isOn = runningProject !== undefined && runningProject === item.id;
      const seconds = todayBy.get(item.id) || 0;
      const showTime = seconds >= 60 || isOn;
      // Sichtbar sind Name und heutige Zeit. Die unsichtbaren Wörter machen daraus für
      // Vorlesehilfen einen Satz: «Stempeln auf Mathe 3b, heute 2:48, läuft».
      const key = h('button', {
        type: 'button', class: isOn ? 'key is-on' : 'key',
        'aria-current': isOn ? 'true' : null,
        title: info.name, // zeigt lange Namen ganz, wenn die Taste sie kürzt
        dataset: { project: item.id === null ? '' : item.id },
        style: { '--swatch': info.color },
        onClick: () => startOn(item.id),
      },
        h('span', { class: 'key__strip', 'aria-hidden': 'true' }),
        h('span', { class: 'key__name' },
          h('span', { class: 'visually-hidden' }, t('punch.key_prefix')), ' ', info.name),
        h('span', { class: 'key__time' },
          showTime ? h('span', { class: 'visually-hidden' }, t('punch.key_today')) : null,
          ' ',
          h('span', { class: 'key__value' }, showTime ? duration(seconds) : ''),
          isOn ? h('span', { class: 'visually-hidden' }, t('punch.key_running')) : null),
      );
      keys.append(key);
      if (focusedId !== null && key.dataset.project === focusedId) key.focus();
    }
  }

  /** Fortschritt zum Tagessoll, eine Zeile pro Arbeitgeber mit Soll. */
  function renderTargets() {
    const rows = (store.status.today.employers || []).filter((item) => item.target_seconds > 0);
    const signature = JSON.stringify(rows.map((item) => [item.employer, item.name, Math.floor(item.seconds / 60), item.target_seconds]));
    if (signature === targetsSignature) return;
    targetsSignature = signature;
    targets.hidden = rows.length === 0;
    targets.replaceChildren(...rows.map((item) => {
      const share = Math.min(1, item.seconds / item.target_seconds);
      return h('div', { class: item.reached ? 'target is-reached' : 'target' },
        h('span', { class: 'target__name' }, item.name),
        h('span', { class: 'target__bar', 'aria-hidden': 'true' },
          h('span', { class: 'target__fill', style: { width: `${share * 100}%` } })),
        h('span', { class: 'target__value' },
          item.reached
            ? t('target.reached', { worked: duration(item.seconds), target: duration(item.target_seconds) })
            : t('target.progress', { worked: duration(item.seconds), target: duration(item.target_seconds) })));
    }));
  }

  function renderStatus() {
    const status = store.status;
    if (!status) return;
    const running = status.running;
    const isRunning = Boolean(running);
    pauseBar.render();
    renderTargets();

    machine.classList.toggle('is-on', isRunning);
    punchButton.classList.toggle('is-on', isRunning);
    stateLamp.classList.toggle('lamp--on', isRunning);
    punchLabel.textContent = t(isRunning ? 'punch.out' : 'punch.in');
    if (isRunning) {
      const info = projectInfo(running.project);
      stateText.textContent = t('punch.state_on', { project: info.name, time: clockTime(running.start) });
      punchHint.textContent = '';
    } else {
      stateText.textContent = status.pause
        ? t('punch.state_pause', { kind: pauseName(status.pause.kind), time: clockTime(status.pause.start) })
        : t('punch.state_off');
      punchHint.textContent = t('punch.resume', { project: projectInfo(status.last_project).name });
    }

    // Zuerst das Kürzel der Tastatur, dann die Taste des Pedals; genannt wird nur, was angemeldet ist.
    const combos = (status.hotkeys && status.hotkeys.keys) || {};
    const shortcut = combos.secondary && combos.secondary.active ? combos.secondary.combo : '';
    const pedal = combos.primary && combos.primary.active ? combos.primary.combo : '';
    if (shortcut && pedal) hotkeyHint.textContent = t('punch.hotkey_hint_both', { keys: shortcut, pedal });
    else if (shortcut) hotkeyHint.textContent = t('punch.hotkey_hint', { keys: shortcut });
    else if (pedal) hotkeyHint.textContent = t('punch.hotkey_hint_pedal', { pedal });
    else hotkeyHint.textContent = '';

    // Kommentarfeld: gehört immer zu genau einem Abschnitt.
    const entryId = isRunning ? running.id : null;
    if (entryId !== commentEntry) {
      flushComment(); // noch nicht gespeicherten Text dem alten Abschnitt gutschreiben
      commentEntry = entryId;
      commentField.value = isRunning ? running.comment : '';
      commentState.textContent = '';
    } else if (isRunning && !commentDirty && document.activeElement !== commentField
      && commentField.value !== running.comment) {
      commentField.value = running.comment;
    }
    commentField.disabled = !isRunning;
    commentField.placeholder = t(isRunning ? 'punch.comment_placeholder' : 'punch.comment_disabled');

    renderKeys();
    tick();
  }

  let shownDate = null;

  async function loadCard() {
    if (!store.status) return;
    const today = store.status.today.date;
    try {
      const listing = await api.get(`/api/entries?from=${today}&to=${today}`);
      shownDate = today;
      card.render(today, listing, { today: true });
    } catch (error) {
      showError(error);
    }
  }

  function tick() {
    const status = store.status;
    if (!status) return;
    const parts = clockParts(runningSeconds());
    const text = parts.hours + parts.minutes + parts.seconds;
    digits.forEach((element, index) => {
      if (element.textContent !== text[index]) element.textContent = text[index];
    });
    counter.setAttribute('aria-label', status.running
      ? t('punch.counter_on', { duration: durationWords(runningSeconds()) })
      : t('punch.counter_off'));
    counter.classList.toggle('is-idle', !status.running);
    todayValue.textContent = duration(todaySeconds());

    if (status.running) {
      const key = keys.querySelector('.key.is-on .key__value');
      if (key) {
        const base = (status.today.by_project.find((item) => item.project === status.running.project) || {}).seconds || 0;
        const sinceStatus = Math.max(0, (now() - Date.parse(status.now)) / 1000);
        key.textContent = duration(base + sinceStatus);
      }
    }
    card.tick();
    // Nach Mitternacht beginnt eine neue Karte.
    if (shownDate && shownDate !== status.today.date) loadCard();
  }

  const unsubscribe = [
    on('status', renderStatus),
    on('data', () => {
      renderStatus();
      loadCard();
    }),
    on('tick', tick),
  ];
  renderStatus();
  loadCard();

  return () => {
    flushComment();
    unsubscribe.forEach((off) => off());
  };
}
