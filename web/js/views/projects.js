// Projekte anlegen, umbenennen, einfärben, archivieren und löschen – und Arbeitgeber mit ihrem Tagessoll.

import { api } from '../api.js';
import { confirmDialog, showError, toast } from '../components/feedback.js';
import { clear, h, icon } from '../dom.js';
import { duration } from '../format.js';
import { t } from '../i18n.js';
import { PALETTE, displayColor, on, refreshStatus, store } from '../store.js';

let counter = 0;

/** Dialog zum Ändern von Name und Farbe. Gibt true zurück, wenn gespeichert wurde. */
function editDialog(project) {
  return new Promise((resolve) => {
    counter += 1;
    const prefix = `project-${counter}`;
    const nameField = h('input', { type: 'text', id: `${prefix}-name`, maxLength: 60, required: true, value: project.name });
    const current = project.color.toLowerCase();
    const isPaletteColor = PALETTE.some((entry) => entry.light === current);
    const customField = h('input', { type: 'color', id: `${prefix}-custom`, value: current });
    const swatches = PALETTE.map((entry, index) => h('label', { class: 'swatch-choice' },
      h('input', {
        type: 'radio', name: `${prefix}-color`, value: entry.light, checked: entry.light === current,
      }),
      h('span', { class: 'swatch swatch--large', style: { '--swatch': displayColor(entry.light) }, 'aria-hidden': 'true' }),
      h('span', { class: 'visually-hidden' }, t(`color.${index + 1}`)),
    ));
    const customChoice = h('label', { class: 'swatch-choice swatch-choice--custom' },
      h('input', { type: 'radio', name: `${prefix}-color`, value: 'custom', checked: !isPaletteColor }),
      h('span', null, t('projects.custom_color')),
    );
    customField.addEventListener('input', () => {
      customChoice.querySelector('input').checked = true;
    });
    const problem = h('p', { class: 'form-error', role: 'alert', hidden: true });
    const cancel = h('button', { type: 'button', class: 'button' }, t('action.cancel'));
    const save = h('button', { type: 'submit', class: 'button button--primary' }, t('action.save'));
    const form = h('form', { class: 'form', novalidate: true },
      h('h2', { id: `${prefix}-title`, class: 'dialog__title' }, t('projects.edit_title')),
      h('div', { class: 'field' },
        h('label', { htmlFor: `${prefix}-name` }, t('projects.name')), nameField),
      h('fieldset', { class: 'field' },
        h('legend', null, t('projects.color')),
        h('div', { class: 'swatch-row' }, swatches),
        h('div', { class: 'swatch-row' }, customChoice,
          h('label', { class: 'visually-hidden', htmlFor: `${prefix}-custom` }, t('projects.custom_color')),
          customField)),
      problem,
      h('div', { class: 'dialog__actions' }, cancel, save),
    );
    const dialog = h('dialog', { class: 'dialog', 'aria-labelledby': `${prefix}-title` }, form);
    let saved = false;

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const chosen = form.querySelector(`input[name="${prefix}-color"]:checked`);
      const color = !chosen || chosen.value === 'custom' ? customField.value : chosen.value;
      const changes = {};
      if (nameField.value.trim() !== project.name) changes.name = nameField.value;
      if (color.toLowerCase() !== current) changes.color = color;
      try {
        if (Object.keys(changes).length) await api.patch(`/api/projects/${project.id}`, changes);
        saved = true;
        dialog.close();
      } catch (error) {
        problem.textContent = error.message;
        problem.hidden = false;
      }
    });
    cancel.addEventListener('click', () => dialog.close());
    dialog.addEventListener('close', () => {
      dialog.remove();
      resolve(saved);
    });
    document.body.append(dialog);
    dialog.showModal();
    nameField.select();
  });
}

/** Zwei Felder für eine Dauer in Stunden und Minuten. */
function targetFields(prefix, minutes) {
  const hours = h('input', {
    type: 'number', id: `${prefix}-hours`, min: 0, max: 24, step: 1, value: Math.floor(minutes / 60), class: 'input--short',
  });
  const mins = h('input', {
    type: 'number', id: `${prefix}-minutes`, min: 0, max: 59, step: 1, value: minutes % 60, class: 'input--short',
  });
  const node = h('div', { class: 'field__with-unit' },
    hours, h('label', { htmlFor: `${prefix}-hours` }, t('employer.hours')),
    mins, h('label', { htmlFor: `${prefix}-minutes` }, t('employer.minutes')));
  const read = () => (Math.max(0, Math.round(Number(hours.value) || 0)) * 60) + Math.max(0, Math.round(Number(mins.value) || 0));
  return { node, read, reset: () => { hours.value = 0; mins.value = 0; } };
}

/** Dialog zum Ändern eines Arbeitgebers. Gibt true zurück, wenn gespeichert wurde. */
function employerDialog(employer) {
  return new Promise((resolve) => {
    counter += 1;
    const prefix = `employer-${counter}`;
    const nameField = h('input', { type: 'text', id: `${prefix}-name`, maxLength: 60, required: true, value: employer.name });
    const target = targetFields(prefix, employer.target_minutes);
    const problem = h('p', { class: 'form-error', role: 'alert', hidden: true });
    const cancel = h('button', { type: 'button', class: 'button' }, t('action.cancel'));
    const form = h('form', { class: 'form', novalidate: true },
      h('h2', { id: `${prefix}-title`, class: 'dialog__title' }, t('employer.edit_title')),
      h('div', { class: 'field' }, h('label', { htmlFor: `${prefix}-name` }, t('employer.name')), nameField),
      h('fieldset', { class: 'field' },
        h('legend', null, t('employer.target')),
        target.node,
        h('p', { class: 'field-hint' }, t('employer.target_hint'))),
      problem,
      h('div', { class: 'dialog__actions' }, cancel,
        h('button', { type: 'submit', class: 'button button--primary' }, t('action.save'))));
    const dialog = h('dialog', { class: 'dialog', 'aria-labelledby': `${prefix}-title` }, form);
    let saved = false;
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      try {
        await api.patch(`/api/employers/${employer.id}`, { name: nameField.value, target_minutes: target.read() });
        saved = true;
        dialog.close();
      } catch (error) {
        problem.textContent = error.message;
        problem.hidden = false;
      }
    });
    cancel.addEventListener('click', () => dialog.close());
    dialog.addEventListener('close', () => {
      dialog.remove();
      resolve(saved);
    });
    document.body.append(dialog);
    dialog.showModal();
    nameField.select();
  });
}

export function mount(container) {
  const nameField = h('input', {
    type: 'text', id: 'project-new', maxLength: 60, autocomplete: 'off', placeholder: t('projects.new_placeholder'),
  });
  const problem = h('p', { class: 'form-error', role: 'alert', hidden: true });
  const activeHolder = h('div');
  const archivedHolder = h('div');

  const employerName = h('input', {
    type: 'text', id: 'employer-new', maxLength: 60, autocomplete: 'off', placeholder: t('employer.new_placeholder'),
  });
  const employerTarget = targetFields('employer-new', 0);
  const employerProblem = h('p', { class: 'form-error', role: 'alert', hidden: true });
  const employerHolder = h('div');

  container.append(
    h('h1', { class: 'view-title' }, t('projects.title')),
    h('div', { class: 'sheet' },
      h('p', { class: 'lead' }, t('projects.lead')),
      h('form', { class: 'quick-add quick-add--wide', novalidate: true, onSubmit: create },
        h('div', { class: 'field field--grow' },
          h('label', { htmlFor: 'project-new' }, t('projects.new_label')), nameField),
        h('button', { type: 'submit', class: 'button button--primary' }, icon('plus'), t('projects.create'))),
      problem,
      activeHolder,
      archivedHolder),
    h('section', { class: 'sheet', 'aria-labelledby': 'employers-title' },
      h('h2', { id: 'employers-title', class: 'sheet__title' }, t('employer.title')),
      h('p', { class: 'lead' }, t('employer.lead')),
      h('form', { class: 'quick-add quick-add--wide', novalidate: true, onSubmit: createEmployer },
        h('div', { class: 'field field--grow' },
          h('label', { htmlFor: 'employer-new' }, t('employer.new_label')), employerName),
        h('fieldset', { class: 'field' },
          h('legend', null, t('employer.target')), employerTarget.node),
        h('button', { type: 'submit', class: 'button button--primary' }, icon('plus'), t('employer.create'))),
      employerProblem,
      employerHolder),
  );

  async function create(event) {
    event.preventDefault();
    problem.hidden = true;
    try {
      const project = await api.post('/api/projects', { name: nameField.value });
      nameField.value = '';
      toast(t('projects.created', { name: project.name }));
      await refreshStatus();
      await load();
    } catch (error) {
      if (error.offline) return;
      problem.textContent = error.message;
      problem.hidden = false;
      nameField.focus();
    }
  }

  async function createEmployer(event) {
    event.preventDefault();
    employerProblem.hidden = true;
    try {
      const employer = await api.post('/api/employers', { name: employerName.value, target_minutes: employerTarget.read() });
      employerName.value = '';
      employerTarget.reset();
      toast(t('employer.created', { name: employer.name }));
      await refreshStatus();
      await load();
    } catch (error) {
      if (error.offline) return;
      employerProblem.textContent = error.message;
      employerProblem.hidden = false;
      employerName.focus();
    }
  }

  async function act(task, message) {
    try {
      await task();
      if (message) toast(message);
      await refreshStatus();
      await load();
    } catch (error) {
      showError(error);
    }
  }

  /** Auswahlfeld «Arbeitgeber» für ein Projekt (oder für «Allgemein», wenn project null ist). */
  function employerSelect(employers, current, label, onChange) {
    const select = h('select', { class: 'select--compact', 'aria-label': label },
      h('option', { value: '', selected: !current }, t('employer.none')),
      employers.map((item) => h('option', { value: item.id, selected: item.id === current }, item.name)));
    select.addEventListener('change', () => onChange(select.value || null));
    return select;
  }

  function row(project, employers) {
    const actions = [
      h('button', {
        type: 'button', class: 'button button--quiet',
        onClick: async () => {
          if (await editDialog(project)) act(async () => {}, t('projects.saved'));
        },
      }, icon('edit'), t('action.edit')),
      project.archived
        ? h('button', {
          type: 'button', class: 'button button--quiet',
          onClick: () => act(() => api.patch(`/api/projects/${project.id}`, { archived: false }),
            t('projects.restored', { name: project.name })),
        }, t('projects.restore'))
        : h('button', {
          type: 'button', class: 'button button--quiet',
          onClick: () => act(() => api.patch(`/api/projects/${project.id}`, { archived: true }),
            t('projects.archived', { name: project.name })),
        }, icon('archive'), t('projects.archive')),
    ];
    if (project.count === 0) {
      actions.push(h('button', {
        type: 'button', class: 'button button--quiet button--danger-text',
        onClick: async () => {
          const confirmed = await confirmDialog({
            title: t('projects.delete_title'),
            text: t('projects.delete_text', { name: project.name }),
            confirmLabel: t('action.delete'),
          });
          if (confirmed) act(() => api.del(`/api/projects/${project.id}`), t('projects.deleted', { name: project.name }));
        },
      }, icon('trash'), t('action.delete')));
    }
    return h('tr', null,
      h('th', { scope: 'row', class: 'projects__name' },
        h('span', { class: 'swatch swatch--large', style: { '--swatch': displayColor(project.color) }, 'aria-hidden': 'true' }),
        project.name),
      h('td', null, employerSelect(employers, project.employer, t('employer.of', { project: project.name }),
        (employer) => act(() => api.patch(`/api/projects/${project.id}`, { employer }), t('employer.assigned')))),
      h('td', { class: 'is-number', dataset: { label: t('projects.entries') } }, String(project.count)),
      h('td', { class: 'is-number', dataset: { label: t('projects.time') } }, duration(project.seconds)),
      h('td', { class: 'projects__actions' }, actions),
    );
  }

  /** «Allgemein» ist Zeit ohne Projekt. Es lässt sich nicht umbenennen, aber einem Arbeitgeber zuschreiben. */
  function generalRow(data) {
    const info = { name: t('project.general') };
    return h('tr', { class: 'projects__general' },
      h('th', { scope: 'row', class: 'projects__name' },
        h('span', { class: 'swatch swatch--large swatch--general', 'aria-hidden': 'true' }),
        info.name,
        h('small', { class: 'projects__note' }, t('projects.general_note'))),
      h('td', null, employerSelect(data.employers, data.general, t('employer.of', { project: info.name }),
        (employer) => act(() => api.post('/api/employers/general', { employer }), t('employer.assigned')))),
      h('td', { class: 'is-number projects__blank' }, '–'),
      h('td', { class: 'is-number projects__blank' }, '–'),
      h('td', { class: 'projects__blank' }));
  }

  function table(projects, captionKey, data, withGeneral) {
    return h('table', { class: 'plain-table projects' },
      h('caption', { class: 'visually-hidden' }, t(captionKey)),
      h('thead', null, h('tr', null,
        h('th', { scope: 'col' }, t('projects.name')),
        h('th', { scope: 'col' }, t('employer.column')),
        h('th', { scope: 'col', class: 'is-number' }, t('projects.entries')),
        h('th', { scope: 'col', class: 'is-number' }, t('projects.time')),
        h('th', { scope: 'col' }, h('span', { class: 'visually-hidden' }, t('card.actions'))))),
      h('tbody', null, withGeneral ? generalRow(data) : null, projects.map((project) => row(project, data.employers))));
  }

  function employerTable(data) {
    if (!data.employers.length) return h('p', { class: 'empty' }, t('employer.empty'));
    return h('table', { class: 'plain-table projects' },
      h('caption', { class: 'visually-hidden' }, t('employer.title')),
      h('thead', null, h('tr', null,
        h('th', { scope: 'col' }, t('employer.name')),
        h('th', { scope: 'col', class: 'is-number' }, t('employer.target')),
        h('th', { scope: 'col', class: 'is-number' }, t('employer.projects')),
        h('th', { scope: 'col' }, h('span', { class: 'visually-hidden' }, t('card.actions'))))),
      h('tbody', null, data.employers.map((employer) => h('tr', null,
        h('th', { scope: 'row', class: 'projects__name' }, employer.name),
        h('td', { class: 'is-number', dataset: { label: t('employer.target') } },
          employer.target_minutes ? duration(employer.target_minutes * 60) : t('employer.no_target')),
        h('td', { class: 'is-number', dataset: { label: t('employer.projects') } }, String(employer.projects)),
        h('td', { class: 'projects__actions' },
          h('button', {
            type: 'button', class: 'button button--quiet',
            onClick: async () => {
              if (await employerDialog(employer)) act(async () => {}, t('employer.saved'));
            },
          }, icon('edit'), t('action.edit')),
          h('button', {
            type: 'button', class: 'button button--quiet button--danger-text',
            onClick: async () => {
              const confirmed = await confirmDialog({
                title: t('employer.delete_title'),
                text: t('employer.delete_text', { name: employer.name }),
                confirmLabel: t('action.delete'),
              });
              if (confirmed) act(() => api.del(`/api/employers/${employer.id}`), t('employer.deleted', { name: employer.name }));
            },
          }, icon('trash'), t('action.delete')))))));
  }

  async function load() {
    try {
      const [{ projects }, data] = await Promise.all([api.get('/api/projects?usage=1'), api.get('/api/employers')]);
      store.employers = data;
      const active = projects.filter((project) => !project.archived);
      const archived = projects.filter((project) => project.archived);
      clear(activeHolder);
      clear(archivedHolder);
      activeHolder.append(table(active, 'projects.active_caption', data, true));
      if (!active.length) activeHolder.append(h('p', { class: 'empty' }, t('projects.empty')));
      if (archived.length) {
        archivedHolder.append(h('details', { class: 'archive' },
          h('summary', null, t('projects.archived_heading', { count: archived.length })),
          h('p', { class: 'field-hint' }, t('projects.archived_note')),
          table(archived, 'projects.archived_caption', data, false)));
      }
      clear(employerHolder).append(employerTable(data));
    } catch (error) {
      showError(error);
    }
  }

  load();
  return on('data', () => {
    // Nicht neu zeichnen, solange jemand in einem Feld tippt, eine Auswahl offen hat oder ein Dialog offen ist.
    const busy = document.activeElement && ['INPUT', 'SELECT'].includes(document.activeElement.tagName);
    if (!document.querySelector('dialog[open]') && !busy) load();
  });
}
