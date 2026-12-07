// Texte der Oberfläche. Sie stehen in lang/<sprache>.json; dieselbe Datei
// benutzt auch das Programmfenster.

let strings = {};

export async function loadLanguage(language = 'de') {
  const response = await fetch(`lang/${language}.json`, { cache: 'no-store' });
  if (!response.ok) throw new Error(`Sprachdatei ${language} fehlt`);
  strings = await response.json();
  document.documentElement.lang = language;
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
