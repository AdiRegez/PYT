// Dialog zum Nachtragen und Korrigieren von Zeitabschnitten.

import { api } from '../api.js';
import { h } from '../dom.js';
import { addDays, dateKey, duration, timeFieldValue } from '../format.js';
import { t } from '../i18n.js';
import { activeProjects, projectInfo, refreshStatus, store } from '../store.js';

let counter = 0;

function projectOptions(selectedId) {
  const options = [h('option', { value: '' }, t('project.general'))];
  const listed = activeProjects();
  // Ein archiviertes Projekt bleibt wählbar, wenn der Abschnitt schon darauf gebucht ist.
  if (selectedId && !listed.some((project) => project.id === selectedId)) {
    const info = projectInfo(selectedId);
    options.push(h('option', { value: selectedId },
      info.known ? t('project.archived_option', { name: info.name }) : info.name));
  }
  for (const project of listed) options.push(h('option', { value: project.id }, project.name));
  return options;
}

function minutesBetween(from, to) {
  const [fh, fm] = from.split(':').map(Number);
  const [th, tm] = to.split(':').map(Number);
  return th * 60 + tm - (fh * 60 + fm);
}

/**
 * Öffnet den Dialog.
 *
 * mode 'create'  – neuen Abschnitt nachtragen; date gibt den Tag vor
 * mode 'edit'    – gespeicherten Abschnitt ändern; entry ist der Abschnitt
 * mode 'running' – laufenden Abschnitt ändern (Beginn, Projekt, Kommentar)
 *
 * Gibt ein Versprechen zurück: true, wenn gespeichert wurde.
 */
export function openEntryDialog({ mode, entry = null, date = null }) {
  return new Promise((resolve) => {
    counter += 1;
    const prefix = `entry-${counter}`;
    const running = mode === 'running';

    const initial = {
      date: entry ? dateKey(entry.start) : (date || dateKey(new Date())),
      from: entry ? timeFieldValue(entry.start) : '',
      to: entry && entry.end ? timeFieldValue(entry.end) : '',
      endDate: entry && entry.end ? dateKey(entry.end) : null,
      project: (entry && entry.project) || '',
      comment: (entry && entry.comment) || '',
    };

    const dateField = h('input', { type: 'date', id: `${prefix}-date`, required: true, value: initial.date, max: dateKey(new Date()) });
    const fromField = h('input', { type: 'time', id: `${prefix}-from`, required: true, value: initial.from });
    const toField = h('input', { type: 'time', id: `${prefix}-to`, required: true, value: initial.to });
    const projectField = h('select', { id: `${prefix}-project` }, projectOptions(initial.project));
    projectField.value = initial.project;
    const commentField = h('textarea', {
      id: `${prefix}-comment`, rows: 3, maxLength: 2000, value: initial.comment,
      placeholder: t('entry.comment_placeholder'),
    });
    const hint = h('p', { class: 'field-hint', id: `${prefix}-hint` });
    const problem = h('p', { class: 'form-error', role: 'alert', hidden: true });
    const save = h('button', { type: 'submit', class: 'button button--primary' }, t('action.save'));
    const cancel = h('button', { type: 'button', class: 'button' }, t('action.cancel'));

    const titles = { create: 'entry.title_create', edit: 'entry.title_edit', running: 'entry.title_running' };

    const form = h('form', { class: 'form', novalidate: true },
      h('h2', { id: `${prefix}-title`, class: 'dialog__title' }, t(titles[mode])),
      running ? h('p', { class: 'dialog__text' }, t('entry.running_note')) : null,
      h('div', { class: 'form__row' },
        h('div', { class: 'field' },
          h('label', { htmlFor: `${prefix}-date` }, t('entry.date')), dateField),
        h('div', { class: 'field' },
          h('label', { htmlFor: `${prefix}-from` }, t(running ? 'entry.since' : 'entry.from')), fromField),
        running ? null : h('div', { class: 'field' },
          h('label', { htmlFor: `${prefix}-to` }, t('entry.to')), toField),
      ),
      hint,
      h('div', { class: 'field' },
        h('label', { htmlFor: `${prefix}-project` }, t('entry.project')), projectField),
      h('div', { class: 'field' },
        h('label', { htmlFor: `${prefix}-comment` }, t('entry.comment')), commentField),
      problem,
      h('div', { class: 'dialog__actions' }, cancel, save),
    );
    const dialog = h('dialog', { class: 'dialog', 'aria-labelledby': `${prefix}-title` }, form);

    /** Berechnet das Enddatum: Liegt «Bis» vor «Von», endet der Abschnitt am Folgetag. */
    function endDateFor(day, from, to) {
      return minutesBetween(from, to) < 0 ? addDays(day, 1) : day;
    }

    function updateHint() {
      hint.textContent = '';
      if (running || !fromField.value || !toField.value) return;
      const minutes = minutesBetween(fromField.value, toField.value);
      const unchanged = entry && fromField.value === initial.from && toField.value === initial.to
        && dateField.value === initial.date;
      if (unchanged) {
        hint.textContent = t('entry.hint_duration', { duration: duration(entry.seconds) });
      } else if (minutes > 0) {
        hint.textContent = t('entry.hint_duration', { duration: duration(minutes * 60) });
      } else if (minutes < 0) {
        hint.textContent = t('entry.hint_next_day', { duration: duration((minutes + 1440) * 60) });
      }
    }

    function showProblem(text) {
      problem.textContent = text;
      problem.hidden = false;
    }

    async function submit(event) {
      event.preventDefault();
      problem.hidden = true;
      const day = dateField.value;
      const from = fromField.value;
      const to = toField.value;
      if (!day || !from || (!running && !to)) {
        showProblem(t('error.invalid_time'));
        return;
      }
      const project = projectField.value || null;
      const comment = commentField.value;
      const timesChanged = day !== initial.date || from !== initial.from || (!running && to !== initial.to);
      if (!running && timesChanged && minutesBetween(from, to) === 0) {
        showProblem(t('error.end_before_start'));
        return;
      }

      // Unveränderte Zeiten werden nicht mitgeschickt. So bleiben ihre Sekunden erhalten.
      const startUnchanged = entry && day === initial.date && from === initial.from;
      const start = startUnchanged ? entry.start : `${day}T${from}`;
      let end = null;
      if (!running) {
        const endDay = endDateFor(day, from, to);
        const endUnchanged = entry && to === initial.to && endDay === initial.endDate;
        end = endUnchanged ? entry.end : `${endDay}T${to}`;
      }

      save.disabled = true;
      try {
        if (mode === 'create') {
          await api.post('/api/entries', { start, end, project, comment });
        } else {
          const changes = {};
          if (timesChanged) {
            changes.start = start;
            if (!running) changes.end = end;
          }
          if (project !== (initial.project || null)) changes.project = project;
          if (comment !== initial.comment) changes.comment = comment;
          if (Object.keys(changes).length) {
            if (running) await api.patch('/api/running', changes);
            else await api.patch(`/api/entries/${entry.id}`, changes);
          }
        }
        saved = true;
        dialog.close();
      } catch (error) {
        showProblem(error.offline ? t('offline.text') : error.message);
      } finally {
        save.disabled = false;
      }
    }

    let saved = false;
    form.addEventListener('submit', submit);
    cancel.addEventListener('click', () => dialog.close());
    for (const field of [dateField, fromField, toField]) field.addEventListener('input', updateHint);
    dialog.addEventListener('close', async () => {
      dialog.remove();
      if (saved) await refreshStatus();
      resolve(saved);
    });

    document.body.append(dialog);
    updateHint();
    dialog.showModal();
    if (mode !== 'create') commentField.focus();
    else fromField.focus();
  });
}

/** Der laufende Abschnitt in der Form, die der Dialog erwartet. */
export function runningAsEntry() {
  const running = store.status && store.status.running;
  if (!running) return null;
  return { id: running.id, start: running.start, end: null, project: running.project, comment: running.comment };
}
