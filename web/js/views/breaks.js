// Pausen: Tagesprogramme für Bewegungspausen und Arbeitsanker.
//
// Ein Tagesprogramm legt fest, wie oft PYT an eine Bewegungspause erinnert, welche
// Aktivitäten es vorschlägt, wann Ruhe herrscht und zu welchen festen Uhrzeiten ein
// Arbeitsanker fällig ist. Das Programm selbst läuft im PYT-Programm; diese Ansicht
// zeigt den Stand und erlaubt das Einrichten.

import { api } from '../api.js';
import { confirmDialog, showError, toast } from '../components/feedback.js';
import { createPauseBar } from '../components/pausebar.js';
import { clear, h, icon } from '../dom.js';
import { clockTime, duration } from '../format.js';
import { t } from '../i18n.js';
import { now, on, refreshStatus, store } from '../store.js';

const REFRESH_MS = 15000;
const SHOWN_ACTIVITIES = 3;

let counter = 0;

/** Dialog zum Anlegen (program = null) oder Bearbeiten eines Tagesprogramms. Gibt true zurück, wenn gespeichert wurde. */
function programDialog(program) {
  return new Promise((resolve) => {
    counter += 1;
    const prefix = `program-${counter}`;
    const source = program || {
      name: '', interval_minutes: 45, only_while_working: true, activities: [], quiet: [], anchors: [],
    };

    const nameField = h('input', {
      type: 'text', id: `${prefix}-name`, maxLength: 60, required: true, value: source.name,
      autocomplete: 'off', placeholder: t('breaks.name_placeholder'),
    });
    const intervalField = h('input', {
      type: 'number', id: `${prefix}-interval`, min: 0, max: 240, step: 1, value: source.interval_minutes,
    });
    const workingField = h('input', { type: 'checkbox', id: `${prefix}-working`, checked: source.only_while_working });
    // Aktivitäten: ein Feld pro Aktivität. Die Reihenfolge lässt sich durch Ziehen am Griff ändern,
    // oder mit den Pfeilen (für Tastatur und Touch).
    const activities = (() => {
      const holder = h('ol', { class: 'sortlist', 'aria-describedby': `${prefix}-activities-hint` });
      let dragged = null;
      const move = (line, step) => {
        const other = step < 0 ? line.previousElementSibling : line.nextElementSibling;
        if (!other) return;
        holder.insertBefore(line, step < 0 ? other : other.nextElementSibling);
        line.querySelector(step < 0 ? '.sortlist__up' : '.sortlist__down').focus();
      };
      const add = (text = '') => {
        const field = h('input', {
          type: 'text', maxLength: 120, value: text, spellcheck: true,
          placeholder: t('breaks.activity_placeholder'), 'aria-label': t('breaks.activity_label'),
        });
        const handle = h('span', { class: 'sortlist__handle', draggable: 'true', title: t('breaks.activity_drag') },
          icon('grip'));
        const line = h('li', { class: 'sortlist__item' }, handle, field,
          h('button', {
            type: 'button', class: 'icon-button sortlist__up', title: t('breaks.activity_up'),
            'aria-label': t('breaks.activity_up'), onClick: () => move(line, -1),
          }, icon('up')),
          h('button', {
            type: 'button', class: 'icon-button sortlist__down', title: t('breaks.activity_down'),
            'aria-label': t('breaks.activity_down'), onClick: () => move(line, 1),
          }, icon('down')),
          h('button', {
            type: 'button', class: 'icon-button icon-button--danger', title: t('breaks.remove_row'),
            'aria-label': t('breaks.remove_row'), onClick: () => line.remove(),
          }, icon('trash')));
        handle.addEventListener('dragstart', (event) => {
          dragged = line;
          event.dataTransfer.effectAllowed = 'move';
          event.dataTransfer.setData('text/plain', field.value);
          event.dataTransfer.setDragImage(line, 16, 16);
          // Erst nach dem Start markieren, sonst trägt auch das Bild unter dem Mauszeiger die Markierung.
          setTimeout(() => line.classList.add('is-dragging'), 0);
        });
        handle.addEventListener('dragend', () => {
          line.classList.remove('is-dragging');
          dragged = null;
        });
        line.addEventListener('dragover', (event) => {
          if (!dragged) return;
          event.preventDefault();
          event.dataTransfer.dropEffect = 'move';
          if (dragged === line) return;
          const box = line.getBoundingClientRect();
          const after = event.clientY > box.top + box.height / 2;
          holder.insertBefore(dragged, after ? line.nextElementSibling : line);
        });
        line.addEventListener('drop', (event) => event.preventDefault());
        holder.append(line);
        return field;
      };
      source.activities.forEach((text) => add(text));
      return { holder, add, read: () => [...holder.querySelectorAll('input')].map((field) => field.value) };
    })();

    /** Eine Liste von Zeilen, die sich ergänzen und entfernen lassen. */
    function rowList(makeFields, initial) {
      const holder = h('div');
      const add = (values) => {
        const fields = makeFields(values || {});
        const line = h('div', { class: 'rowline' }, fields.nodes,
          h('button', {
            type: 'button', class: 'icon-button icon-button--danger', title: t('breaks.remove_row'),
            'aria-label': t('breaks.remove_row'), onClick: () => line.remove(),
          }, icon('trash')));
        line.read = fields.read;
        holder.append(line);
        return fields;
      };
      initial.forEach(add);
      return { holder, add, read: () => [...holder.children].map((line) => line.read()) };
    }

    const quietRows = rowList((values) => {
      const from = h('input', { type: 'time', value: values.from || '', 'aria-label': t('breaks.quiet_from') });
      const to = h('input', { type: 'time', value: values.to || '', 'aria-label': t('breaks.quiet_to') });
      const label = h('input', {
        type: 'text', maxLength: 80, value: values.label || '', placeholder: t('breaks.quiet_label'),
        'aria-label': t('breaks.quiet_label'),
      });
      return {
        nodes: [from, h('span', { class: 'rowline__dash', 'aria-hidden': 'true' }, '–'), to, label],
        first: from,
        read: () => ({ from: from.value, to: to.value, label: label.value }),
      };
    }, source.quiet);

    const anchorRows = rowList((values) => {
      const time = h('input', { type: 'time', value: values.time || '', 'aria-label': t('breaks.anchor_time') });
      const label = h('input', {
        type: 'text', maxLength: 80, value: values.label || '', placeholder: t('breaks.anchor_label'),
        'aria-label': t('breaks.anchor_label'),
      });
      return { nodes: [time, label], first: time, read: () => ({ time: time.value, label: label.value }) };
    }, source.anchors);

    const problem = h('p', { class: 'form-error', role: 'alert', hidden: true });
    const cancel = h('button', { type: 'button', class: 'button' }, t('action.cancel'));
    const save = h('button', { type: 'submit', class: 'button button--primary' }, t('action.save'));

    const form = h('form', { class: 'form', novalidate: true },
      h('h2', { id: `${prefix}-title`, class: 'dialog__title' }, t(program ? 'breaks.edit_title' : 'breaks.create_title')),
      h('div', { class: 'field' },
        h('label', { htmlFor: `${prefix}-name` }, t('breaks.name')), nameField),
      h('div', { class: 'field' },
        h('label', { htmlFor: `${prefix}-interval` }, t('breaks.interval')),
        h('div', { class: 'field__with-unit' }, intervalField, h('span', null, t('breaks.interval_unit')))),
      h('div', { class: 'check' }, workingField,
        h('label', { htmlFor: `${prefix}-working` }, t('breaks.only_working'))),
      h('p', { class: 'field-hint' }, t('breaks.only_working_hint')),
      h('fieldset', { class: 'fieldset' },
        h('legend', null, t('breaks.activities')),
        h('p', { class: 'field-hint', id: `${prefix}-activities-hint` }, t('breaks.activities_hint')),
        activities.holder,
        h('button', {
          type: 'button', class: 'button button--small', onClick: () => activities.add().focus(),
        }, icon('plus', 16), t('breaks.activity_add'))),
      h('fieldset', { class: 'fieldset' },
        h('legend', null, t('breaks.quiet')),
        h('p', { class: 'field-hint' }, t('breaks.quiet_hint')),
        quietRows.holder,
        h('button', {
          type: 'button', class: 'button button--small', onClick: () => quietRows.add().first.focus(),
        }, icon('plus', 16), t('breaks.quiet_add'))),
      h('fieldset', { class: 'fieldset' },
        h('legend', null, t('breaks.anchors')),
        h('p', { class: 'field-hint' }, t('breaks.anchors_hint')),
        anchorRows.holder,
        h('button', {
          type: 'button', class: 'button button--small', onClick: () => anchorRows.add().first.focus(),
        }, icon('plus', 16), t('breaks.anchor_add'))),
      problem,
      h('div', { class: 'dialog__actions' }, cancel, save),
    );
    const dialog = h('dialog', { class: 'dialog dialog--wide', 'aria-labelledby': `${prefix}-title` }, form);
    let saved = false;

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      problem.hidden = true;
      const interval = Number(intervalField.value);
      const payload = {
        name: nameField.value,
        interval_minutes: Number.isInteger(interval) ? interval : -1,
        only_while_working: workingField.checked,
        activities: activities.read(),
        // Ganz leere Zeilen gelten als nicht vorhanden.
        quiet: quietRows.read().filter((row) => row.from || row.to || row.label.trim()),
        anchors: anchorRows.read().filter((row) => row.time || row.label.trim()),
      };
      save.disabled = true;
      try {
        if (program) await api.patch(`/api/health/programs/${program.id}`, payload);
        else await api.post('/api/health/programs', payload);
        saved = true;
        dialog.close();
      } catch (error) {
        problem.textContent = error.offline ? t('offline.text') : error.message;
        problem.hidden = false;
      } finally {
        save.disabled = false;
      }
    });
    cancel.addEventListener('click', () => dialog.close());
    dialog.addEventListener('close', () => {
      dialog.remove();
      resolve(saved);
    });
    document.body.append(dialog);
    dialog.showModal();
    nameField.focus();
  });
}

/** Was ein Programm tut, in wenigen Zeilen. */
function facts(program) {
  const lines = [];
  if (program.interval_minutes) {
    lines.push(t(program.only_while_working ? 'breaks.fact_interval_work' : 'breaks.fact_interval_clock',
      { minutes: program.interval_minutes }));
    if (program.activities.length) {
      let list = program.activities.slice(0, SHOWN_ACTIVITIES).join(', ');
      const more = program.activities.length - SHOWN_ACTIVITIES;
      if (more > 0) list = t('breaks.fact_more', { list, count: more });
      lines.push(t('breaks.fact_activities', { list }));
    }
  } else {
    lines.push(t('breaks.fact_no_interval'));
  }
  if (program.quiet.length) {
    const list = program.quiet.map((item) => (
      item.label ? `${item.from}–${item.to} (${item.label})` : `${item.from}–${item.to}`
    )).join(', ');
    lines.push(t('breaks.fact_quiet', { list }));
  }
  if (program.anchors.length) {
    lines.push(t('breaks.fact_anchors', { list: program.anchors.map((item) => `${item.time} ${item.label}`).join(', ') }));
  }
  return lines.map((line) => h('li', null, line));
}

export function mount(container) {
  let data = null;
  let fetchedAt = 0;

  const activeField = h('select', { id: 'active-program' });
  const stateLamp = h('span', { class: 'lamp', 'aria-hidden': 'true' });
  const stateText = h('span');
  const stateLine = h('p', { class: 'today__state', 'aria-live': 'polite' }, stateLamp, stateText);
  const planHolder = h('div');
  const tileDone = h('dd', null, '0');
  const tileSkipped = h('dd', null, '0');
  const tileWeek = h('dd', null, '0');
  const muteHolder = h('div', { class: 'toolbar' });
  const soundField = h('input', { type: 'checkbox', id: 'reminder-sound' });
  const programsHolder = h('div');
  const pauseBar = createPauseBar({ large: true });
  const pauseToday = h('p', { class: 'field-hint' });

  container.append(
    h('h1', { class: 'view-title' }, t('breaks.title')),
    h('p', { class: 'lead' }, t('breaks.lead')),
    h('section', { class: 'sheet', 'aria-labelledby': 'breaks-pause' },
      h('h2', { id: 'breaks-pause', class: 'panel__title' }, t('pause.heading')),
      h('p', { class: 'lead' }, t('pause.lead')),
      pauseBar.element,
      pauseToday),
    h('div', { class: 'breaks' },
      h('section', { class: 'sheet', 'aria-labelledby': 'breaks-today' },
        h('h2', { id: 'breaks-today', class: 'panel__title' }, t('breaks.today_title')),
        h('div', { class: 'field' },
          h('label', { htmlFor: 'active-program' }, t('breaks.active_label')), activeField),
        stateLine,
        h('h3', { class: 'subhead' }, t('breaks.tiles_title')),
        h('dl', { class: 'tiles' },
          h('div', { class: 'tile' }, h('dt', null, t('breaks.tile_done')), tileDone),
          h('div', { class: 'tile' }, h('dt', null, t('breaks.tile_skipped')), tileSkipped),
          h('div', { class: 'tile' }, h('dt', null, t('breaks.tile_week')), tileWeek)),
        planHolder,
        h('h3', { class: 'subhead' }, t('breaks.mute_title')),
        h('p', { class: 'field-hint subhead__hint' }, t('breaks.mute_hint')),
        muteHolder,
        h('h3', { class: 'subhead' }, t('breaks.reminder_title')),
        h('p', { class: 'field-hint subhead__hint' }, t('breaks.test_hint')),
        h('div', { class: 'toolbar' },
          h('button', { type: 'button', class: 'button', onClick: () => act(() => api.post('/api/health/test')) },
            icon('bell'), t('breaks.test'))),
        h('div', { class: 'check' }, soundField,
          h('label', { htmlFor: 'reminder-sound' }, t('breaks.sound')))),
      h('section', { class: 'sheet', 'aria-labelledby': 'breaks-programs' },
        h('h2', { id: 'breaks-programs', class: 'panel__title' }, t('breaks.programs_title')),
        h('p', { class: 'lead' }, t('breaks.programs_lead')),
        programsHolder,
        h('button', { type: 'button', class: 'button button--primary', onClick: () => edit(null) },
          icon('plus'), t('breaks.new')))),
  );

  /** Führt eine Änderung aus und zeigt danach den neuen Stand. */
  async function act(task, message) {
    try {
      render(await task());
      if (message) toast(message);
      refreshStatus();
    } catch (error) {
      showError(error);
      load();
    }
  }

  async function edit(program) {
    if (await programDialog(program)) {
      toast(t('breaks.saved'));
      await load();
      refreshStatus();
    }
  }

  async function remove(program) {
    const confirmed = await confirmDialog({
      title: t('breaks.delete_title'),
      text: t('breaks.delete_text', { name: program.name }),
      confirmLabel: t('action.delete'),
    });
    if (confirmed) act(() => api.del(`/api/health/programs/${program.id}`), t('breaks.deleted', { name: program.name }));
  }

  activeField.addEventListener('change', () => {
    const programId = activeField.value || null;
    const program = data && data.programs.find((item) => item.id === programId);
    act(() => api.post('/api/health/active', { program: programId }),
      program ? t('breaks.now_active', { name: program.name }) : t('breaks.stopped'));
  });

  soundField.addEventListener('change', async () => {
    try {
      await api.patch('/api/settings', { reminder_sound: soundField.checked });
      toast(t('breaks.saved'));
    } catch (error) {
      soundField.checked = !soundField.checked;
      showError(error);
    }
  });

  function mute(minutes) {
    act(() => api.post('/api/health/mute', { minutes }).then((result) => {
      toast(result.muted_until ? t('breaks.muted', { time: clockTime(result.muted_until) }) : t('breaks.unmuted'));
      return result;
    }));
  }

  // ---------------------------------------------------------------- Anzeige

  /** Sekunden bis zur nächsten Bewegungspause, seit der letzten Abfrage weitergezählt. */
  function remainingSeconds() {
    const counting = data.active && !data.quiet && !data.pending && (data.working || !data.counts_work_time);
    const passed = counting ? Math.max(0, (now() - fetchedAt) / 1000) : 0;
    return Math.max(0, data.next_move_seconds - passed);
  }

  function renderState() {
    if (!data) return;
    let text;
    let lit = false;
    if (!data.programs.length) {
      text = t('breaks.state_no_programs');
    } else if (!data.active) {
      text = t('breaks.state_none');
    } else if (data.pending) {
      text = t('breaks.state_pending');
      lit = true;
    } else if (data.muted_until) {
      text = t('breaks.state_muted', { time: clockTime(data.muted_until) });
    } else if (data.quiet) {
      text = data.quiet.label
        ? t('breaks.state_quiet_named', { label: data.quiet.label, time: data.quiet.to })
        : t('breaks.state_quiet', { time: data.quiet.to });
    } else if (data.next_move_seconds === null) {
      const waiting = data.counts_work_time && !data.working;
      text = t(waiting ? 'breaks.state_anchors_waiting' : 'breaks.state_anchors_only');
      lit = !waiting;
    } else {
      const minutes = Math.max(1, Math.ceil(remainingSeconds() / 60));
      if (data.counts_work_time && !data.working) {
        text = t('breaks.state_waiting_work', { minutes });
      } else {
        text = t(data.counts_work_time ? 'breaks.state_next_work' : 'breaks.state_next_clock', { minutes });
        lit = true;
      }
    }
    if (stateText.textContent !== text) stateText.textContent = text;
    stateLamp.classList.toggle('lamp--on', lit);
    stateLine.classList.toggle('is-on', lit);
  }

  function renderPlan() {
    clear(planHolder);
    if (!data.active) return;
    planHolder.append(h('h3', { class: 'subhead' }, t('breaks.plan_title')));
    if (!data.plan.length) {
      planHolder.append(h('p', { class: 'empty' }, t('breaks.plan_empty')));
      return;
    }
    planHolder.append(h('ul', { class: 'plan' }, data.plan.map((item) => h('li', {
      class: item.past ? 'plan__item is-past' : 'plan__item',
    },
      h('span', { class: 'plan__time' }, item.kind === 'quiet' ? `${item.time}–${item.to}` : item.time),
      h('span', { class: 'plan__what' }, item.label),
      h('span', { class: 'plan__kind' }, t(item.kind === 'quiet' ? 'breaks.kind_quiet' : 'breaks.kind_anchor')),
    ))));
  }

  function renderMute() {
    clear(muteHolder);
    if (data.muted_until) {
      muteHolder.append(h('button', { type: 'button', class: 'button button--primary', onClick: () => mute(0) },
        t('breaks.mute_off')));
      return;
    }
    const button = (label, minutes) => h('button', { type: 'button', class: 'button', onClick: () => mute(minutes) },
      icon('moon', 16), label);
    muteHolder.append(button(t('breaks.mute_30'), 30), button(t('breaks.mute_60'), 60), button(t('breaks.mute_today'), 'today'));
  }

  function renderPrograms() {
    clear(programsHolder);
    if (!data.programs.length) {
      programsHolder.append(h('p', { class: 'empty' }, t('breaks.programs_empty')));
      return;
    }
    programsHolder.append(h('ul', { class: 'program-list' }, data.programs.map((program) => {
      const isActive = program.id === data.active;
      const isDefault = program.id === data.default;
      return h('li', { class: isActive ? 'program is-active' : 'program' },
        h('div', { class: 'program__head' },
          h('h3', { class: 'program__name' }, program.name),
          isActive ? h('span', { class: 'badge badge--sun' }, t('breaks.badge_active')) : null,
          isDefault ? h('span', { class: 'badge' }, t('breaks.badge_default')) : null),
        h('ul', { class: 'program__facts' }, facts(program)),
        h('div', { class: 'program__actions' },
          isActive
            ? h('button', {
              type: 'button', class: 'button button--small',
              onClick: () => act(() => api.post('/api/health/active', { program: null }), t('breaks.stopped')),
            }, t('breaks.stop_today'))
            : h('button', {
              type: 'button', class: 'button button--small button--primary',
              onClick: () => act(() => api.post('/api/health/active', { program: program.id }),
                t('breaks.now_active', { name: program.name })),
            }, icon('play', 16), t('breaks.use_today')),
          isDefault
            ? h('button', {
              type: 'button', class: 'button button--small',
              onClick: () => act(() => api.post('/api/health/default', { program: null }), t('breaks.default_unset')),
            }, t('breaks.unset_default'))
            : h('button', {
              type: 'button', class: 'button button--small',
              onClick: () => act(() => api.post('/api/health/default', { program: program.id }),
                t('breaks.default_set', { name: program.name })),
            }, icon('star', 16), t('breaks.make_default')),
          h('button', { type: 'button', class: 'button button--small', onClick: () => edit(program) },
            icon('edit', 16), t('action.edit')),
          h('button', {
            type: 'button', class: 'button button--small button--quiet button--danger-text', onClick: () => remove(program),
          }, icon('trash', 16), t('action.delete'))));
    })));
  }

  function render(next) {
    data = next;
    fetchedAt = Date.parse(next.now);

    // Die Auswahl nur neu aufbauen, wenn sich die Programme geändert haben; sonst klappt eine offene Liste zu.
    const signature = JSON.stringify(data.programs.map((program) => [program.id, program.name]));
    if (activeField.dataset.signature !== signature) {
      activeField.dataset.signature = signature;
      clear(activeField).append(
        h('option', { value: '' }, t('breaks.none_option')),
        ...data.programs.map((program) => h('option', { value: program.id }, program.name)),
      );
    }
    activeField.value = data.active || '';
    activeField.disabled = !data.programs.length;

    tileDone.textContent = String(data.today.move_done);
    tileSkipped.textContent = String(data.today.move_skipped);
    tileWeek.textContent = String(data.week.move_done);
    renderState();
    renderPlan();
    renderMute();
    renderPrograms();
  }

  async function load() {
    try {
      render(await api.get('/api/health'));
    } catch (error) {
      showError(error);
    }
  }

  function renderPause() {
    pauseBar.render();
    const today = store.status && store.status.today;
    pauseToday.textContent = today && today.pause_count
      ? t('pause.today', { count: today.pause_count, duration: duration(today.pause_seconds) })
      : t('pause.today_none');
  }
  renderPause();

  api.get('/api/settings').then((settings) => {
    soundField.checked = Boolean(settings.settings.reminder_sound);
  }).catch(showError);

  // Neu laden, wenn sich im Programm etwas getan hat: eine Erinnerung wurde beantwortet,
  // oder es wurde ein- oder ausgestempelt (davon hängt ab, ob die Zeit bis zur Pause zählt).
  const unsubscribe = [
    on('status', () => {
      const status = store.status;
      const health = status && status.health;
      renderPause();
      if (!data || !health || document.querySelector('dialog[open]')) return;
      if (health.rev !== data.rev || Boolean(status.running) !== data.working) load();
    }),
    on('tick', renderState),
  ];
  const timer = setInterval(() => {
    if (!document.querySelector('dialog[open]')) load();
  }, REFRESH_MS);
  load();

  return () => {
    clearInterval(timer);
    unsubscribe.forEach((off) => off());
  };
}
