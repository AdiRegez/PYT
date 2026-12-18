// Kleine Helfer, um HTML-Elemente aufzubauen.
//
// Texte landen immer als Text im Dokument (nie als HTML). Projektnamen und
// Kommentare können deshalb keinen Code einschleusen.

const PROPERTIES = new Set([
  'value', 'checked', 'disabled', 'hidden', 'type', 'href', 'id', 'title', 'name',
  'placeholder', 'min', 'max', 'step', 'required', 'rows', 'maxLength', 'htmlFor',
  'tabIndex', 'selected', 'textContent', 'download', 'autocomplete', 'colSpan',
  'scope', 'readOnly', 'spellcheck', 'src', 'alt',
]);

function append(parent, children) {
  for (const child of children) {
    if (child === null || child === undefined || child === false) continue;
    if (Array.isArray(child)) append(parent, child);
    else parent.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
}

function build(element, props, children) {
  for (const [key, value] of Object.entries(props || {})) {
    if (value === null || value === undefined || value === false) continue;
    if (key === 'class') {
      element.setAttribute('class', value);
    } else if (key === 'style') {
      // Über die Stil-Schnittstelle gesetzt, nicht als Attribut: Das erlaubt die
      // strenge Sicherheitsrichtlinie der Seite.
      for (const [name, text] of Object.entries(value)) element.style.setProperty(name, text);
    } else if (key === 'dataset') {
      Object.assign(element.dataset, value);
    } else if (key.startsWith('on') && typeof value === 'function') {
      element.addEventListener(key.slice(2).toLowerCase(), value);
    } else if (PROPERTIES.has(key) && !(element instanceof SVGElement)) {
      element[key] = value;
    } else {
      element.setAttribute(key, value === true ? '' : String(value));
    }
  }
  append(element, children);
  return element;
}

/** Erzeugt ein HTML-Element: h('button', { class: 'key', onClick: fn }, 'Text'). */
export function h(tag, props, ...children) {
  return build(document.createElement(tag), props, children);
}

/** Erzeugt ein SVG-Element. */
export function svg(tag, props, ...children) {
  return build(document.createElementNS('http://www.w3.org/2000/svg', tag), props, children);
}

export function clear(element) {
  while (element.firstChild) element.removeChild(element.firstChild);
  return element;
}

const ICON_PATHS = {
  edit: 'M4.5 19.5L6 14.5 15.5 5 19 8.5 9.5 18zM6 14.5L9.5 18M13.5 7L17 10.5',
  trash: 'M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13M10 11v6M14 11v6',
  plus: 'M12 5v14M5 12h14',
  left: 'M15 5l-7 7 7 7',
  right: 'M9 5l7 7-7 7',
  close: 'M6 6l12 12M18 6L6 18',
  hand: 'M4.5 19.5L6 14.5 15.5 5 19 8.5 9.5 18zM6 14.5L9.5 18',
  download: 'M12 4v11M7 11l5 5 5-5M5 20h14',
  folder: 'M3 7h6l2 2h10v10H3z',
  archive: 'M4 5h16v4H4zM6 9v10h12V9M10 13h4',
  search: 'M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM20 20l-3.6-3.6',
  check: 'M5 12.5l4.5 4.5L19 7',
  star: 'M12 4l2.4 5 5.6.8-4 3.9.9 5.5-4.9-2.6-4.9 2.6.9-5.5-4-3.9 5.6-.8z',
  bell: 'M6 16v-5a6 6 0 0 1 12 0v5l2 2H4zM10 20a2 2 0 0 0 4 0',
  moon: 'M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z',
  play: 'M8 5.5l10 6.5-10 6.5z',
  up: 'M6 14l6-6 6 6',
  down: 'M6 10l6 6 6-6',
  grip: 'M9 6h.01M15 6h.01M9 12h.01M15 12h.01M9 18h.01M15 18h.01',
};

/** Ein einfaches Strich-Symbol. Rein dekorativ; die Beschriftung trägt der Knopf. */
export function icon(name, size = 18) {
  return svg('svg', {
    class: 'icon', viewBox: '0 0 24 24', width: size, height: size, fill: 'none',
    stroke: 'currentColor', 'stroke-width': '2', 'stroke-linecap': 'round',
    'stroke-linejoin': 'round', 'aria-hidden': 'true', focusable: 'false',
  }, svg('path', { d: ICON_PATHS[name] }));
}
