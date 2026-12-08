// Texte der Oberfläche. Sie stehen in lang/<sprache>.json; dieselbe Datei
// benutzt auch das Programmfenster.

let strings = {};
let current = 'de';

/** Die Sprache, deren Texte gerade geladen sind («de» oder «en»). */
export function language() {
  return current;
}

export async function loadLanguage(code = 'de') {
  const response = await fetch(`lang/${code}.json`, { cache: 'no-store' });
  if (!response.ok) throw new Error(`Sprachdatei ${code} fehlt`);
  strings = await response.json();
  current = code;
  document.documentElement.lang = code;
}

/** Text zu einem Schlüssel. Platzhalter wie {name} werden ersetzt. */
export function t(key, params) {
  const text = Object.prototype.hasOwnProperty.call(strings, key) ? strings[key] : key;
  if (!params) return text;
  return text.replace(/\{(\w+)\}/g, (whole, name) => (
    Object.prototype.hasOwnProperty.call(params, name) ? String(params[name]) : whole
  ));
}

/** Setzt die Texte fest eingebauter Elemente (data-i18n, data-i18n-attr="attribut:schlüssel"). */
export function applyStaticTexts(root = document) {
  for (const element of root.querySelectorAll('[data-i18n]')) {
    element.textContent = t(element.dataset.i18n);
  }
  for (const element of root.querySelectorAll('[data-i18n-attr]')) {
    for (const pair of element.dataset.i18nAttr.split(',')) {
      const [attribute, key] = pair.split(':');
      element.setAttribute(attribute.trim(), t(key.trim()));
    }
  }
}
