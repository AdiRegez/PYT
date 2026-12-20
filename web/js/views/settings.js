// Einstellungen: Tastenkürzel und Pedal, Rückmeldung, Verhalten (mit Sprache), Daten, Über PYT.

import { api } from '../api.js';
import { confirmDialog, showError, toast } from '../components/feedback.js';
import { h, icon } from '../dom.js';
import { t } from '../i18n.js';
import { refreshStatus, store } from '../store.js';

export function mount(container) {
  const holder = h('div', { class: 'settings sheet' });
  container.append(h('h1', { class: 'view-title' }, t('settings.title')), holder);

  /** Text unter einem Tastenkürzel-Feld: aktiv, ausgeschaltet oder der Grund, warum es nicht geht. */
  function hotkeyState(info) {
    if (!info || !info.combo) return { text: t('settings.hotkey_off'), ok: false, neutral: true };
    if (info.active) return { text: t('settings.hotkey_active', { combo: info.combo }), ok: true };
    return {
      text: t(`settings.${info.error || 'hotkey_failed'}`, { combo: info.combo }),
      ok: false,
      neutral: info.error === 'hotkey_unsupported', // kein Fehler, nur ein anderes Betriebssystem
    };
  }

  function render(data) {
    const { settings, hotkeys } = data;

    function hotkeyField(key, name, labelKey, helpKey) {
      const field = h('input', { type: 'text', id: `setting-${key}`, value: settings[key], autocomplete: 'off', spellcheck: false });
      const state = h('p', { class: 'field-state' });
      const problem = h('p', { class: 'form-error', role: 'alert', hidden: true });
      const show = (info) => {
        const result = hotkeyState(info);
        state.textContent = result.text;
        state.classList.toggle('is-ok', result.ok);
        state.classList.toggle('is-neutral', Boolean(result.neutral));
      };
      show(hotkeys.keys[name]);
      field.addEventListener('change', async () => {
        problem.hidden = true;
        try {
          const updated = await api.patch('/api/settings', { [key]: field.value });
          field.value = updated.settings[key];
          show(updated.hotkeys.keys[name]);
          toast(t('settings.saved'));
          refreshStatus();
        } catch (error) {
          if (error.offline) return;
          problem.textContent = error.message;
          problem.hidden = false;
        }
      });
      return h('div', { class: 'field' },
        h('label', { htmlFor: `setting-${key}` }, t(labelKey)),
        field, state, problem,
        h('p', { class: 'field-hint' }, t(helpKey)));
    }

    function checkbox(key, labelKey) {
      const field = h('input', { type: 'checkbox', id: `setting-${key}`, checked: settings[key] });
      field.addEventListener('change', async () => {
        try {
          await api.patch('/api/settings', { [key]: field.checked });
          toast(t('settings.saved'));
        } catch (error) {
          field.checked = !field.checked;
          showError(error);
        }
      });
      return h('div', { class: 'check' }, field, h('label', { htmlFor: `setting-${key}` }, t(labelKey)));
    }

    function numberField(key, labelKey, min, max, unitKey) {
      const field = h('input', { type: 'number', id: `setting-${key}`, min, max, step: 1, value: settings[key] });
      const problem = h('p', { class: 'form-error', role: 'alert', hidden: true });
      let lastGood = settings[key];
      field.addEventListener('change', async () => {
        problem.hidden = true;
        const value = Number(field.value);
        if (!Number.isInteger(value)) {
          field.value = lastGood;
          return;
        }
        try {
          await api.patch('/api/settings', { [key]: value });
          lastGood = value;
          toast(t('settings.saved'));
          refreshStatus();
        } catch (error) {
          if (error.offline) return;
          problem.textContent = error.message;
          problem.hidden = false;
        }
      });
      return h('div', { class: 'field' },
        h('label', { htmlFor: `setting-${key}` }, t(labelKey)),
        h('div', { class: 'field__with-unit' }, field, h('span', null, t(unitKey))),
        problem);
    }

    /** Sprache der Oberfläche. Die Namen der Sprachen stehen immer in der Sprache selbst. */
    function languageField() {
      const field = h('select', { id: 'setting-language', class: 'select--medium' },
        h('option', { value: 'auto' }, t('settings.language_auto')),
        ...data.languages.map((code) => h('option', { value: code }, t(`settings.language_${code}`))));
      field.value = settings.language;
      field.addEventListener('change', async () => {
        try {
          await api.patch('/api/settings', { language: field.value });
          // Alle Texte neu holen: am einfachsten und sichersten mit einem frischen Laden der Seite.
          window.location.reload();
        } catch (error) {
          field.value = settings.language;
          showError(error);
        }
      });
      return h('div', { class: 'field' },
        h('label', { htmlFor: 'setting-language' }, t('settings.language')),
        field,
        h('p', { class: 'field-hint' }, t('settings.language_hint')));
    }

    /** Ein Verweis auf die Webseite von PYT. Er öffnet sich in einem neuen Tab; PYT selbst ruft nichts ab. */
    const outside = (name, text) => h('a', {
      href: data.links[name], target: '_blank', rel: 'noopener noreferrer', dataset: { link: name },
    }, text);

    const section = (titleKey, ...children) => h('section', { class: 'panel settings__section' },
      h('h2', { class: 'panel__title' }, t(titleKey)), ...children);

    holder.replaceChildren(
      section('settings.pedal_title',
        h('p', { class: 'lead' }, t(hotkeys.supported ? 'settings.pedal_lead' : 'settings.pedal_unsupported')),
        // Zuerst das Kürzel, das jede Tastatur kann; das Pedal ist eine Zugabe.
        hotkeyField('hotkey_secondary', 'secondary', 'settings.hotkey_secondary', 'settings.hotkey_secondary_help'),
        hotkeyField('hotkey_primary', 'primary', 'settings.hotkey_primary', 'settings.hotkey_primary_help')),
      section('settings.feedback_title',
        h('p', { class: 'lead' }, t('settings.feedback_lead')),
        checkbox('toast', 'settings.toast'),
        checkbox('sound', 'settings.sound')),
      section('settings.behaviour_title',
        languageField(),
        checkbox('open_browser_on_start', 'settings.open_browser'),
        numberField('min_entry_seconds', 'settings.min_entry', 0, 300, 'settings.unit_seconds'),
        numberField('long_running_hours', 'settings.long_running', 1, 24, 'settings.unit_hours')),
      section('settings.data_title',
        h('p', { class: 'lead' }, t('settings.data_lead')),
        h('p', { class: 'path' }, data.data_dir),
        h('div', { class: 'toolbar' },
          h('button', {
            type: 'button', class: 'button',
            onClick: async () => {
              try {
                await api.post('/api/open-data-folder');
              } catch (error) {
                showError(error);
              }
            },
          }, icon('folder'), t('settings.open_folder')),
          h('button', {
            type: 'button', class: 'button',
            onClick: async () => {
              try {
                const result = await api.post('/api/backup');
                toast(t('settings.backup_done', { file: result.file }));
              } catch (error) {
                showError(error);
              }
            },
          }, icon('download'), t('settings.backup_now'))),
        h('p', { class: 'field-hint' }, t('settings.backup_note'))),
      section('settings.about_title',
        h('div', { class: 'about' },
          h('img', { class: 'about__mark', src: 'img/logo-mark.svg', alt: '' }),
          h('div', { class: 'about__text' },
            h('p', null, t('settings.version', { version: data.version })),
            h('p', null, t('settings.license', { copyright: data.copyright, license: data.license })),
            h('p', null, t('settings.brand')),
            h('p', null, t('settings.privacy')),
            h('p', { class: 'about__links' },
              outside('website', new URL(data.links.website).host),
              outside('imprint', t('link.imprint')),
              outside('privacy', t('link.privacy'))),
            h('p', { class: 'field-hint' }, t('link.note')),
            h('p', { class: 'field-hint' }, t('settings.address', { port: data.port })))),
        h('div', { class: 'toolbar settings__quit' },
          h('button', {
            type: 'button', class: 'button',
            onClick: async () => {
              const running = Boolean(store.status && store.status.running);
              const confirmed = await confirmDialog({
                title: t('window.quit_title'),
                text: t(running ? 'window.quit_running' : 'window.quit_plain'),
                confirmLabel: t('settings.quit'),
              });
              if (!confirmed) return;
              try {
                await api.post('/api/quit');
                toast(t('settings.quit_done'));
              } catch (error) {
                showError(error);
              }
            },
          }, t('settings.quit')))),
    );
  }

  api.get('/api/settings').then(render).catch(showError);
  return null;
}
