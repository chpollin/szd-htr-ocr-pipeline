/* SZD-HTR Viewer — Katalog + Viewer + Edit */
'use strict';

/* ===== Constants ===== */

const ITEMS_PER_PAGE = 50;
const GAMS_BASE = 'https://gams.uni-graz.at/';
const SEARCH_DEBOUNCE_MS = 150;

/* Catalog filter registry: one definition per filter. State, URL params,
   dropdown options, visibility, chips and listeners are wired generically
   from this list (updateFilterOptions, applyFilters, renderActiveFilters,
   buildCatalogHash, parseCatalogParams, initEvents). A new filter is one
   entry here plus one <select> in index.html. options=null means static
   options in the HTML; dependsOn narrows the option source; a URL-set
   value still filters while its dropdown is hidden (chip stays visible). */
const FILTER_DEFS = [
  {
    key: 'collection', param: 'collection', elementId: 'filterCollection',
    chipLabel: v => collectionLabel(v),
    predicate: (o, v) => o.collection === v,
    dependsOn: [],
    options: source => [...new Set(source.map(o => o.collection))].sort()
      .map(c => ({ value: c, label: collectionLabel(c) })),
    visible: () => true,
  },
  {
    key: 'ingest', param: 'ingest', elementId: 'filterIngest',
    chipLabel: v => v,
    chipTitle: v => ingestInfo(v),
    predicate: (o, v) => o.ingestLabel === v,
    dependsOn: ['collection'],
    options: source => {
      const counts = countBy(source, o => o.ingestLabel);
      return [...counts.keys()].sort().map(l => ({
        value: l, label: `${l} (${counts.get(l)})`, title: ingestInfo(l),
      }));
    },
    visible: opts => opts.length > 0,
  },
  {
    key: 'unit', param: 'unit', elementId: 'filterUnit',
    chipLabel: v => v,
    chipTitle: v => state.filters.collection ? `${unitTerm(state.filters.collection)} ${v}` : '',
    predicate: (o, v) => o.unit === v,
    dependsOn: ['collection', 'ingest'],
    // only real groupings; singletons stay reachable via search
    options: source => {
      const counts = countBy(source, o => o.unit);
      return [...counts.keys()].filter(u => counts.get(u) >= 2).sort()
        .map(u => ({ value: u, label: `${u} (${counts.get(u)})` }));
    },
    // only for collections with a unit term (UNIT_TERMS) and a chosen collection
    visible: opts => !!state.filters.collection && hasUnitTerm(state.filters.collection) && opts.length > 0,
    emptyLabel: () => `Alle ${unitTermPlural(state.filters.collection)}`,
  },
  {
    key: 'group', param: 'group', elementId: 'filterGroup',
    chipLabel: v => v,
    predicate: (o, v) => (o.classification || o.groupLabel) === v,
    dependsOn: ['collection'],
    options: source => [...new Set(source.map(o => o.classification || o.groupLabel).filter(Boolean))]
      .sort().map(g => ({ value: g, label: g })),
    visible: () => true,
  },
  /* Set by the links of the statistics page, whose rows are prompt groups. The
     dropdown appears only while the filter is on. */
  {
    key: 'prompt', param: 'prompt', elementId: 'filterPrompt',
    chipLabel: v => `Prompt-Gruppe ${v}`,
    predicate: (o, v) => o.group === v,
    dependsOn: [],
    options: source => [...new Map(source.map(o => [o.group, o.groupLabel]))].sort()
      .map(([v, label]) => ({ value: v, label: `${v} – ${label}` })),
    visible: () => !!state.filters.prompt,
  },
  {
    key: 'confidence', param: 'confidence', elementId: 'filterConfidence',
    chipLabel: v => `Selbsteinschätzung ${CONFIDENCE_LABELS[v] || v}`,
    predicate: (o, v) => o.confidence === v,
    dependsOn: [],
    options: null,
    visible: () => true,
  },
  {
    key: 'reviewStatus', param: 'review_status', elementId: 'filterReviewStatus',
    chipLabel: v => REVIEW_STATUS_LABELS[v] || v,
    predicate: (o, v) => reviewStatusPredicate(o, v),
    dependsOn: [],
    options: null,
    visible: () => state.hasReviewData,
  },
  /* Triage by single quality signal — "Zuerst sichten" lumps all signals
     together, but the signals differ in precision (page_length/page_image
     100%, language 50%), so they need separate work lists. Combinable with
     the status filter. */
  {
    key: 'reviewReason', param: 'reason', elementId: 'filterReviewReason',
    chipLabel: v => REASON_LABELS[v] || v,
    chipTitle: v => REASON_TOOLTIPS[v] || '',
    predicate: (o, v) => (o.needsReviewReasons || []).includes(v),
    dependsOn: ['collection', 'reviewStatus'],
    options: source => {
      const counts = new Map();
      for (const o of source) {
        for (const r of o.needsReviewReasons || []) counts.set(r, (counts.get(r) || 0) + 1);
      }
      return [...counts.entries()].sort((a, b) => b[1] - a[1]).map(([r, n]) => ({
        value: r, label: `${REASON_LABELS[r] || r} (${n})`, title: REASON_TOOLTIPS[r] || '',
      }));
    },
    visible: opts => state.hasReviewData && opts.length > 0,
  },
];

const CONFIDENCE_LABELS = { high: 'hoch', medium: 'mittel', low: 'niedrig' };

function countBy(list, keyFn) {
  const m = new Map();
  for (const o of list) {
    const k = keyFn(o);
    if (k) m.set(k, (m.get(k) || 0) + 1);
  }
  return m;
}

function ingestInfo(label) {
  return ((state.catalogMeta || {}).ingestInfo || {})[label] || '';
}

function collectionLabel(collection) {
  return ((state.catalogMeta || {}).collectionLabels || {})[collection] || collection;
}

function hasUnitTerm(collection) {
  return !!((state.catalogMeta || {}).unitTerms || {})[collection];
}

function unitTerm(collection) {
  return ((state.catalogMeta || {}).unitTerms || {})[collection] || 'Bestandseinheit';
}

function unitTermPlural(collection) {
  const t = unitTerm(collection);
  if (t.endsWith('e')) return t + 'n';      // Mappe -> Mappen
  if (t.endsWith('eit')) return t + 'en';   // Bestandseinheit -> Bestandseinheiten
  return t + 'e';                            // Konvolut -> Konvolute
}

/* Approved while the review tool still entered a fixed name, so the data do not
   say who checked the object. Shown and counted on its own, never as
   human-checked, until someone approves it again under their own name. */
const REVIEWER_UNRECORDED_LABEL = 'Freigegeben, Prüfende:r nicht festgehalten';
const REVIEWER_UNRECORDED_TIP = 'Das Prüfwerkzeug setzte bis Juli 2026 einen festen Namen ein. Wer dieses Objekt geprüft hat, ist nicht festgehalten. Es zählt deshalb nicht als Mensch-geprüft';

function isReviewerUnrecorded(o) {
  return o.reviewerRecorded === false;
}

/* The status comes from the review block of the result file and from nowhere
   else. Everything that shows, counts or filters it goes through these four. */
function isHumanChecked(o) {
  return !isReviewerUnrecorded(o) && (o.reviewStatus === 'gt_verified' || o.reviewStatus === 'approved');
}

function isAgentChecked(o) {
  return o.reviewStatus === 'agent_verified';
}

function isUnchecked(o) {
  return !isHumanChecked(o) && !isAgentChecked(o) && !isReviewerUnrecorded(o);
}

/* Takes the review block and the open queries of the result file over into the
   catalogue entry, on which status and filters rest. */
function setCatalogReview(catalogObj, review, openConsult) {
  catalogObj.reviewStatus = review?.status ?? null;
  catalogObj.correctedSinceApproval = !!review?.corrected_at;
  catalogObj.groundTruthLapsed = review?.previous_status === 'gt_verified';
  catalogObj.openConsult = openConsult;
  if (review?.reviewer_recorded === false) catalogObj.reviewerRecorded = false;
  else delete catalogObj.reviewerRecorded;
}

function reviewStatusPredicate(o, v) {
  if (v === 'human_verified') return isHumanChecked(o);
  if (v === 'agent_verified') return isAgentChecked(o);
  if (v === 'reviewer_unrecorded') return isReviewerUnrecorded(o);
  if (v === 'unchecked') return isUnchecked(o);
  if (v === 'priority') return isUnchecked(o) && !!o.needsReview;
  if (v === 'unflagged') return isUnchecked(o) && !o.needsReview;
  if (v === 'consult') return !!o.openConsult;
  if (v === 'corrected') return !!o.correctedSinceApproval;
  return true;
}

const SAVE_TIMEOUT_MS = 30000;
const LS_KEY = 'szd-htr-edits';
const LS_FIT_KEY = 'szd-htr-fit-mode';
const LS_REVIEWER_KEY = 'szd-htr-reviewer';
const SS_CATALOG_KEY = 'szd-htr-catalog';

const PROMPT_INFO = {
  handschrift:        { letter: 'A', label: 'Handschrift',        tip: 'Handschriftliche Dokumente (Tageb\u00fccher, Notizbücher, Manuskripte). Kurrent/Latein gemischt, violette Tinte, h\u00e4ufige Abk\u00fcrzungen.' },
  typoskript:         { letter: 'B', label: 'Typoskript',         tip: 'Maschinenschrift und Durchschl\u00e4ge (v.a. Vertr\u00e4ge). Handschriftliche Erg\u00e4nzungen, konservativ markieren.' },
  formular:           { letter: 'C', label: 'Formular',           tip: 'Amtsformulare, Urkunden. Vorgedruckte + handschriftliche Felder, Stempel nur in Notes.' },
  kurztext:           { letter: 'D', label: 'Kurztext',           tip: 'Kurze Dokumente (Karten, Eintrittskarten). Maximale Pr\u00e4zision bei minimalem Text.' },
  tabellarisch:       { letter: 'E', label: 'Tabellarisch',       tip: 'Register, Verzeichnisse, Kalender. Spalten mit | getrennt, leere Zellen markiert.' },
  korrekturfahne:     { letter: 'F', label: 'Korrekturfahne',     tip: 'Druckfahnen mit handschriftlichen Korrekturen. Basis-Text erhalten, Streichungen/Einf\u00fcgungen integrieren.' },
  konvolut:           { letter: 'G', label: 'Konvolut',           tip: 'Gemischte Materialien (Manuskript, Typoskript, Fragmente). Jede Seite unabh\u00e4ngig, Materialwechsel notieren.' },
  zeitungsausschnitt: { letter: 'H', label: 'Zeitungsausschnitt', tip: 'Zeitungsausschnitte, oft Fraktur. Mehrspaltig links→rechts, handschriftliche Annotationen nur in Notes.' },
  korrespondenz:      { letter: 'I', label: 'Korrespondenz',      tip: 'Briefe, Postkarten, Telegramme. Briefstruktur erhalten (Datum/Anrede/Schluss), Abk\u00fcrzungen aufl\u00f6sen.' },
};

/* Modellkonsensus compares the texts of two models. It says how far they agree,
   not whether they are right. The category also counts shared words, so it does
   not follow from the CER alone (compute_consensus in pipeline/verify.py). */
const CONSENSUS_LABELS = { consensus_verified: 'Verifiziert', consensus_moderate: 'Moderat', consensus_review: 'Abweichung', consensus_divergent: 'Divergent' };
const CONSENSUS_TOOLTIPS = {
  consensus_verified: 'Beide Modelle lesen praktisch denselben Text',
  consensus_moderate: 'Beide Modelle lesen ähnlichen Text mit kleinen Abweichungen',
  consensus_review: 'Die beiden Modelle weichen stärker voneinander ab',
  consensus_divergent: 'Die beiden Modelle lesen verschiedenen Text',
};
const AGREEMENT_LABELS = { high: 'Verifiziert', moderate: 'Moderat', low: 'Abweichung' };

/* ===== State ===== */

const state = {
  catalog: [],
  collections: [],
  collectionData: {},       // cached: { "werke": { objects: [...] }, ... }
  filteredObjects: [],
  currentObjectId: null,
  currentPage: 0,
  catalogPage: 0,
  searchQuery: '',
  sortField: 'collection',
  sortAsc: true,
  filters: Object.fromEntries(FILTER_DEFS.map(def => [def.key, ''])),
  catalogScroll: 0,          // where the list stood when an object was opened
  returnTo: null,            // id of the object left last, marked in the list
  catalogMeta: {},
  editMode: false,
  diffMode: false,
  diffTab: 'consensus',
  hasReviewData: false,
  editedTranscriptions: new Map(), // editKey → { transcription, base }, only while not stored in results/
  editing: null,             // { objectId, page, text, base } as the textarea was opened
  aboutHtml: null,             // loaded from about.json
  isLocal: false,             // the review server has answered
  fitMode: 'height',         // 'height' or 'width'
  layoutVisible: false,      // layout region overlay on/off
  reviewer: '',              // Name, unter dem Reviews gespeichert werden
  suggestedReviewer: '',     // git config user.name, from /api/status
  reviewerAsked: false,      // Nachfrage schon abgelehnt? (nicht erneut nerven)
  statsCharts: [],           // Chart.js instances for stats page (destroyed on re-render)
};

/* ===== Utilities ===== */

function escapeHtml(value) {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#x27;');
}

/* Search form of a text: lower case, without diacritics. Umlauts are also kept
   in their written-out form, so "Büro", "Buro" and "Buero" find the same. */
function foldText(text) {
  return String(text ?? '').normalize('NFD').toLowerCase().replace(/ß/g, 'ss').replace(/\p{M}/gu, '');
}

function searchForms(text) {
  const spelled = String(text ?? '').normalize('NFC').toLowerCase()
    .replace(/ä/g, 'ae').replace(/ö/g, 'oe').replace(/ü/g, 'ue');
  return `${foldText(text)} ${foldText(spelled)}`;
}

/* The id without the model name. Addresses use it, so that a link survives a
   new run with another model. */
function bareId(id) {
  return id.split('_').slice(0, 2).join('_');
}

function percent(fraction) {
  return `${(fraction * 100).toLocaleString('de', { minimumFractionDigits: 1, maximumFractionDigits: 1 })} %`;
}

/* ===== Transkriptions-Markup =====
   Rendert die Marker des Annotationsprotokolls (knowledge/transcription-guidelines.md §3)
   in der Leseansicht. Bisher wurde nur ~~Tilgung~~ dargestellt, alle anderen Marker
   standen als roher Text da — Einfuegungen waren im Review nicht als solche erkennbar.

   Die geschweiften Klammern bekommen bewusst ZWEI Darstellungen. Der VLM nutzt {}
   massenhaft als Wortsegmentierungs-Rauschen; nach der Auswertung in
   pipeline/marker_enrich.py sind rund 81% der {} keine echten Einfuegungen. Wuerde
   die Leseansicht jedes {} als Einfuegung auszeichnen, waere die Auszeichnung
   ueberwiegend falsch. Deshalb spiegelt renderMarkupLine() die konservative Regel
   aus marker_enrich.py: was dort zu <add> wird, erscheint hier als Einfuegung; alles
   andere als "bleibt literal". Damit zeigt der Viewer genau das, was der TEI-Export
   spaeter erzeugt — die Reviewerin sieht vor dem Approve, ob ihre Auszeichnung traegt.

   Achtung bei Aenderungen: pipeline/marker_enrich.py ist die Referenz. Wer dort die
   Regel anpasst, muss sie hier nachziehen (Tests: pipeline/test_marker_enrich.py). */

const MARKUP_PLACEHOLDER = new Set(['eingefuegt', 'eingefügt']);
// Trailing-Satzzeichen, die nicht zum unsicheren Wort gehoeren. ";" bewusst nicht,
// sonst wird eine HTML-Entity wie &amp; zerschnitten (wie in marker_enrich.py).
const MARKUP_TRAIL = '.,:!?)"\'»«';

function renderTranscription(text) {
  if (!text) return '';
  return escapeHtml(text).split('\n').map(renderMarkupLine).join('\n');
}

function renderMarkupLine(line) {
  // Ganzzeilige Label-Marker: [Stempel: X], [Poststempel: X], [Marginalie: X]
  const note = line.match(/^(\s*)\[(Stempel|Poststempel|Marginalie):\s?(.*)\]\s*$/);
  if (note) {
    const kind = note[2];
    return `${note[1]}<span class="tm tm-note" data-tooltip="${kind}">${note[3]}</span>`;
  }

  // Gedrehter Text (Protokoll §3.7): [quer: X] = 90°, [kopf: X] = 180°.
  // Der Text wird nicht wirklich gedreht dargestellt — das waere im Fliesstext
  // unlesbar. Ein Symbol plus Tooltip genuegt, um den Befund sichtbar zu machen.
  const rot = line.match(/^(\s*)\[(quer|kopf):\s?(.+?)\]\s*$/i);
  if (rot) {
    const quer = rot[2].toLowerCase() === 'quer';
    const sym = quer ? '↻' : '⇅';
    const label = quer ? 'quer geschrieben (90°)' : 'kopfstehend (180°)';
    return `${rot[1]}<span class="tm tm-rot" data-tooltip="${label}"><span class="tm-rot__sym">${sym}</span>${rot[3]}</span>`;
  }

  let s = line;

  // WORT[?] — unsichere Lesung (50-90% sicher). Markiert das Wort, nicht die
  // nachfolgende Interpunktion.
  s = s.replace(/([^\s[\]{}~]+)\[\?\]/g, (full, tok) => {
    let core = tok;
    while (core && MARKUP_TRAIL.includes(core[core.length - 1])) core = core.slice(0, -1);
    if (!core) return full;
    return `<span class="tm tm-unclear" data-tooltip="unsichere Lesung">${core}</span>${tok.slice(core.length)}`;
  });

  // [...N...] / [...] — unleserliche Passage, Klammer bleibt sichtbar
  s = s.replace(/\[\.{3}(\d+)\.{3}\]/g,
    (_, n) => `<span class="tm tm-gap" data-tooltip="unleserlich, ca. ${n} Zeichen">[…${n}…]</span>`);
  s = s.replace(/\[\.{3}\]/g, '<span class="tm tm-gap" data-tooltip="unleserlich">[…]</span>');

  // ~~x~~ — Tilgung, nur bei ausbalancierten Markern
  if ((s.match(/~~/g) || []).length % 2 === 0) {
    s = s.replace(/~~([^~[\]{}]+?)~~/g, '<del class="tm tm-del" data-tooltip="gestrichen">$1</del>');
  }

  // {x} — Einfuegung, nur wo marker_enrich.py sie auch als <add> exportieren wuerde
  s = s.replace(/\{([^{}~[\]]+)\}/g, (full, payload, offset) => {
    if (!markupIsRealInsertion(s, payload, offset, full.length)) {
      return `<span class="tm tm-brace" data-tooltip="Geschweifte Klammer, wird nicht als Einfügung exportiert">${full}</span>`;
    }
    return `<ins class="tm tm-add" data-tooltip="Einfügung (über der Zeile oder am Rand)">${payload}</ins>`;
  });

  return s;
}

/** Konservative Einfuegungs-Regel, spiegelt pipeline/marker_enrich.py Schritt 5. */
function markupIsRealInsertion(line, payload, offset, length) {
  if ((line.match(/\{/g) || []).length !== 1) return false;   // >=2 pro Zeile: Rauschen
  if ((line.match(/\}/g) || []).length !== 1) return false;
  if (MARKUP_PLACEHOLDER.has(payload.trim().toLowerCase())) return false;
  if (payload.trimEnd().endsWith('-')) return false;           // Worttrennungs-Fragment
  if (payload.trim().split(/\s+/).length > 2) return false;    // Mehrwort: unplausibel
  // Allein auf der Zeile: keine Einfuegung, sondern eigenstaendiger Text
  const before = line.slice(0, offset).trim();
  const after = line.slice(offset + length).trim();
  return !!(before || after);
}

function debounce(fn, ms) {
  let timer;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), ms);
  };
}

function editKey(objectId, page) {
  return `${objectId}:${page}`;
}

function showToast(message, durationMs = 2000) {
  const el = document.getElementById('toast');
  if (!el) return;
  // An open dialog covers everything outside it.
  (document.querySelector('dialog[open]') || document.body).append(el);
  el.textContent = message;
  el.classList.add('visible');
  clearTimeout(el._timer);
  el._timer = setTimeout(() => el.classList.remove('visible'), durationMs);
}

/* ===== Tooltips =====
   One element for all texts in data-tooltip, placed inside the window. It shows
   on hover, on keyboard focus and, for parts that do nothing else, on a tap. */

let tooltipTarget = null;
let tooltipTimer;

function initTooltips() {
  document.addEventListener('pointerover', e => {
    if (e.pointerType === 'touch') return;
    const target = e.target.closest('[data-tooltip]');
    if (target === tooltipTarget) return;
    hideTooltip();
    if (target) scheduleTooltip(target, 400);
  });
  document.addEventListener('focusin', e => {
    const target = e.target.closest('[data-tooltip]');
    if (target && e.target.matches(':focus-visible')) scheduleTooltip(target, 0);
  });
  document.addEventListener('focusout', hideTooltip);
  document.addEventListener('keydown', e => { if (e.key !== 'Tab') hideTooltip(); });
  document.addEventListener('scroll', hideTooltip, { passive: true, capture: true });
  document.addEventListener('click', e => {
    const target = e.target.closest('[data-tooltip]');
    const again = target === tooltipTarget;
    hideTooltip();
    if (e.pointerType === 'touch' && target && !again && !target.closest('a, button, input, select, tr')) {
      scheduleTooltip(target, 0);
    }
  });
}

function scheduleTooltip(target, delay) {
  hideTooltip();
  tooltipTarget = target;
  tooltipTimer = setTimeout(() => {
    if (!target.isConnected || !target.dataset.tooltip) return;
    const el = document.getElementById('tooltip');
    (target.closest('dialog') || document.body).append(el);
    el.textContent = target.dataset.tooltip;
    el.classList.remove('is-hidden');
    target.setAttribute('aria-describedby', 'tooltip');
    const at = target.getBoundingClientRect();
    const { width, height } = el.getBoundingClientRect();
    const left = at.left + at.width / 2 - width / 2;
    el.style.left = `${Math.max(8, Math.min(left, document.documentElement.clientWidth - width - 8))}px`;
    el.style.top = `${at.top - height - 8 > 0 ? at.top - height - 8 : Math.min(at.bottom + 8, innerHeight - height - 8)}px`;
  }, delay);
}

function hideTooltip() {
  clearTimeout(tooltipTimer);
  tooltipTarget?.removeAttribute('aria-describedby');
  tooltipTarget = null;
  document.getElementById('tooltip').classList.add('is-hidden');
}

/* ===== Local Detection ===== */

/* Editing needs the review server, not only a local address. Any other local
   server would show the buttons and then refuse every save. */
async function detectLocal() {
  if (!['localhost', '127.0.0.1'].includes(location.hostname)) return;
  try {
    const resp = await fetch('/api/status', { signal: AbortSignal.timeout(5000) });
    const answer = await resp.json();
    state.isLocal = answer.server === 'szd-htr-serve';
    if (answer.reviewer !== 'Unbekannt') state.suggestedReviewer = answer.reviewer || '';
  } catch { /* no review server: the viewer stays read-only */ }
}

/* ===== Reviewer-Identitaet =====
   Jeder Review wird namentlich zugeschrieben (review.reviewed_by im Ergebnis-
   JSON). Kein Name ist im Code fest verdrahtet — der Checkout liegt auf
   mehreren Rechnern, und eine falsche Zuschreibung entwertet die Aussage von
   "approved"/"gt_verified".

   Quelle in dieser Reihenfolge:
     1. localStorage (in diesem Browser gesetzt, per Klick aenderbar)
     2. Nachfrage beim ersten Schreibzugriff, vorbelegt mit dem Vorschlag des
        lokalen Servers (SZD_REVIEWER, sonst git config user.name)
   Ohne Namen wird nichts freigegeben. */

function setReviewer(name) {
  const clean = (name || '').trim().replace(/\s+/g, ' ').slice(0, 80);
  state.reviewer = clean;
  try {
    if (clean) localStorage.setItem(LS_REVIEWER_KEY, clean);
    else localStorage.removeItem(LS_REVIEWER_KEY);
  } catch { /* ignore */ }
  renderReviewerChip();
  return clean;
}

function initReviewer() {
  try { state.reviewer = localStorage.getItem(LS_REVIEWER_KEY) || ''; } catch { state.reviewer = ''; }
  renderReviewerChip();
}

/* Name for a write access. The suggestion of the server only fills the question:
   a name nobody has confirmed says nothing about who checked. An approval asks
   until there is a name; a correction asks once and is stored without one. */
function ensureReviewer(needed = false) {
  if (state.reviewer) return state.reviewer;
  if (state.reviewerAsked && !needed) return '';
  state.reviewerAsked = true;
  const input = prompt(
    'Unter welchem Namen arbeitest du in diesem Browser?\n\n' +
    'Der Name steht bei jeder Korrektur und Freigabe und wird mit den Ergebnissen veröffentlicht.',
    state.suggestedReviewer
  );
  if (input === null) return '';
  return setReviewer(input);
}

function promptReviewerChange() {
  const input = prompt('Name für Korrekturen und Freigaben in diesem Browser:', state.reviewer || state.suggestedReviewer);
  if (input === null) return;
  const clean = setReviewer(input);
  state.reviewerAsked = false;
  showToast(clean ? `Änderungen werden unter „${clean}“ gespeichert` : 'Name gelöscht');
}

function renderReviewerChip() {
  const el = document.getElementById('workspaceReviewer');
  if (!el) return;
  const name = state.reviewer;
  el.textContent = name ? `Prüfname: ${name}` : 'Prüfname festlegen';
  el.classList.toggle('is-unset', !name);
  el.dataset.tooltip = name
    ? 'Unter diesem Namen werden Korrekturen und Freigaben gespeichert und veröffentlicht. Klicken zum Ändern'
    : 'Unter diesem Namen werden Korrekturen und Freigaben gespeichert. Klicken zum Festlegen';
}

/* ===== Editorial Workspace Panel (local-only, collapsed by default) =====
   Collapsed shows a single-line summary (uncommitted count + last commit time +
   action count). Expanded shows full Recent Activity / Uncommitted / Quick Actions.
   User preference persisted in localStorage under LS_WORKSPACE_COLLAPSED_KEY. */

const GITHUB_COMMITS_URL =
  'https://api.github.com/repos/chpollin/szd-htr-ocr-pipeline/commits?path=results&per_page=5';

const LS_WORKSPACE_COLLAPSED_KEY = 'szd-htr-workspace-collapsed';

// Cached status for summary-line rendering.
const workspaceStatus = {
  uncommitted: undefined, // integer, null if unknown, undefined while asked for
  lastCommit: null,    // { iso, sha, author } or null
};

function relativeTime(iso) {
  const t = new Date(iso).getTime();
  if (!t) return '';
  const diff = (Date.now() - t) / 1000;
  if (diff < 60) return 'gerade eben';
  if (diff < 3600) return `vor ${Math.floor(diff / 60)} Min.`;
  if (diff < 86400) return `vor ${Math.floor(diff / 3600)} Std.`;
  if (diff < 604800) return `vor ${Math.floor(diff / 86400)} T.`;
  return new Date(iso).toLocaleDateString('de-AT');
}

async function fetchRecentCommits() {
  const listEl = document.getElementById('workspaceActivity');
  if (!listEl) return;
  listEl.innerHTML = '<li class="workspace__activity-loading">Lade letzte Commits…</li>';
  try {
    const resp = await fetch(GITHUB_COMMITS_URL, { headers: { 'Accept': 'application/vnd.github+json' } });
    if (resp.status === 403) {
      listEl.innerHTML = '<li class="workspace__activity-empty">Das Abfragelimit von GitHub ist erreicht. Bitte später erneut versuchen.</li>';
      return;
    }
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    const commits = await resp.json();
    if (!Array.isArray(commits) || commits.length === 0) {
      listEl.innerHTML = '<li class="workspace__activity-empty">Noch keine Commits zu results/.</li>';
      return;
    }
    // Cache the most recent commit for summary-line + banner-chip reuse.
    const first = commits[0];
    workspaceStatus.lastCommit = {
      iso: first.commit?.author?.date || '',
      sha: (first.sha || '').slice(0, 7),
      author: first.commit?.author?.name || 'unbekannt',
    };
    listEl.innerHTML = commits.map(c => {
      const msg = ((c.commit && c.commit.message) || '').split('\n')[0];
      const author = (c.commit && c.commit.author && c.commit.author.name) || 'unbekannt';
      const when = (c.commit && c.commit.author && c.commit.author.date) || '';
      const sha = (c.sha || '').slice(0, 7);
      const url = c.html_url || '#';
      return `<li class="workspace__commit">
        <a href="${escapeHtml(url)}" target="_blank" rel="noopener" class="workspace__commit-link">
          <span class="workspace__commit-when">${escapeHtml(relativeTime(when))}</span>
          <span class="workspace__commit-msg">${escapeHtml(msg)}</span>
          <span class="workspace__commit-meta">${escapeHtml(author)}, <code>${escapeHtml(sha)}</code></span>
        </a>
      </li>`;
    }).join('');
    updateWorkspaceSummary();
  } catch (err) {
    listEl.innerHTML = `<li class="workspace__activity-empty">GitHub ist nicht erreichbar (${escapeHtml(err.message || 'offline')}).</li>`;
  }
}

async function fetchGitStatus() {
  const el = document.getElementById('workspaceUncommitted');
  if (!el) return;
  try {
    const resp = await fetch('/api/git-status');
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    const data = await resp.json();
    if (data.error) {
      el.innerHTML = `<div class="workspace__uncommitted-big">\u2014</div>
        <div class="workspace__uncommitted-note">${escapeHtml(data.error)}</div>`;
      workspaceStatus.uncommitted = null;
      updateWorkspaceSummary();
      return;
    }
    const n = Number(data.modified) || 0;
    workspaceStatus.uncommitted = n;
    const cls = n > 0 ? 'workspace__uncommitted--dirty' : 'workspace__uncommitted--clean';
    const files = (data.files || []).slice(0, 3).map(f => `<code>${escapeHtml(f)}</code>`).join(' ');
    const extra = data.truncated ? ` <span class="workspace__uncommitted-more">und weitere</span>` : '';
    el.className = `workspace__uncommitted ${cls}`;
    if (n === 0) {
      el.innerHTML = `<div class="workspace__uncommitted-big">0</div>
        <div class="workspace__uncommitted-note">Keine offenen Änderungen unter <code>results/</code>.</div>`;
    } else {
      el.innerHTML = `<div class="workspace__uncommitted-big">${n}</div>
        <div class="workspace__uncommitted-note">${n === 1 ? 'Datei' : 'Dateien'} unter <code>results/</code> geändert${extra}</div>
        <div class="workspace__uncommitted-files">${files}</div>`;
    }
    updateWorkspaceSummary();
  } catch (err) {
    el.innerHTML = `<div class="workspace__uncommitted-big">\u2014</div>
      <div class="workspace__uncommitted-note">Der Git-Stand ist nicht abrufbar.</div>`;
    workspaceStatus.uncommitted = null;
    updateWorkspaceSummary();
  }
}

/* ===== Summary line (collapsed state) ===== */

function updateWorkspaceSummary() {
  const sumU = document.getElementById('workspaceSummaryUncommitted');
  const sumA = document.getElementById('workspaceSummaryActivity');
  if (sumU) {
    if (workspaceStatus.uncommitted === undefined) {
      sumU.textContent = 'Git-Stand wird geladen';
      sumU.className = 'workspace__summary-uncommitted';
    } else if (workspaceStatus.uncommitted === null) {
      sumU.textContent = 'Git-Stand nicht abrufbar';
      sumU.className = 'workspace__summary-uncommitted';
    } else if (workspaceStatus.uncommitted === 0) {
      sumU.textContent = 'keine offenen Änderungen';
      sumU.className = 'workspace__summary-uncommitted workspace__summary-uncommitted--clean';
    } else {
      const n = workspaceStatus.uncommitted;
      sumU.textContent = `${n} ohne Commit`;
      sumU.className = 'workspace__summary-uncommitted workspace__summary-uncommitted--dirty';
    }
  }
  if (sumA) {
    if (workspaceStatus.lastCommit && workspaceStatus.lastCommit.iso) {
      const when = relativeTime(workspaceStatus.lastCommit.iso);
      sumA.textContent = `letzter Commit ${when}`;
    } else {
      sumA.textContent = 'letzter Commit unbekannt';
    }
  }
}


function toggleWorkspaceCollapse(force) {
  const panel = document.getElementById('workspacePanel');
  const body = document.getElementById('workspaceBody');
  const btn = document.getElementById('workspaceSummaryBtn');
  const caret = panel && panel.querySelector('.workspace__summary-caret');
  if (!panel || !body || !btn) return;
  const collapsed = typeof force === 'boolean' ? force : !panel.classList.contains('is-collapsed');
  panel.classList.toggle('is-collapsed', collapsed);
  body.hidden = collapsed;
  btn.setAttribute('aria-expanded', String(!collapsed));
  if (caret) caret.textContent = collapsed ? '▸' : '▾';
  try { localStorage.setItem(LS_WORKSPACE_COLLAPSED_KEY, collapsed ? '1' : '0'); } catch { /* ignore */ }
}

function loadWorkspaceCollapsed() {
  try {
    const saved = localStorage.getItem(LS_WORKSPACE_COLLAPSED_KEY);
    // Default: collapsed. Only expand if user explicitly expanded before.
    return saved !== '0';
  } catch { return true; }
}

function initWorkspaceActions() {
  const panel = document.getElementById('workspacePanel');
  if (!panel) return;
  panel.addEventListener('click', async (ev) => {
    // Refresh button (inside expanded body) \u2014 handle first, it also bubbles up.
    if (ev.target.closest('#workspaceRefreshBtn')) {
      ev.stopPropagation();
      fetchRecentCommits();
      fetchGitStatus();
      return;
    }
    // Reviewer-Chip \u2014 Name aendern, nicht das Panel klappen.
    if (ev.target.closest('#workspaceReviewer')) {
      ev.stopPropagation();
      promptReviewerChange();
      return;
    }
    // Summary bar click \u2014 toggle collapse.
    if (ev.target.closest('#workspaceSummaryBtn')) {
      toggleWorkspaceCollapse();
      return;
    }
    // Quick-action command (copy to clipboard).
    const cmdBtn = ev.target.closest('.workspace__cmd');
    if (cmdBtn) {
      const cmd = cmdBtn.dataset.cmd || '';
      try {
        await navigator.clipboard.writeText(cmd);
        showToast('Befehl kopiert');
      } catch {
        showToast('Kopieren nicht möglich, bitte den Befehl von Hand markieren');
      }
    }
  });
}

function applyWorkspacePanel() {
  const panel = document.getElementById('workspacePanel');
  if (!panel) return;
  if (state.isLocal) {
    panel.hidden = false;
    panel.classList.remove('is-hidden');
    // Restore collapsed/expanded preference. Default: collapsed.
    toggleWorkspaceCollapse(loadWorkspaceCollapsed());
    fetchRecentCommits();
    fetchGitStatus();
  } else {
    panel.hidden = true;
    panel.classList.add('is-hidden');
  }
}


/* ===== Fit Mode ===== */

function loadFitMode() {
  try {
    const saved = localStorage.getItem(LS_FIT_KEY);
    if (saved === 'width' || saved === 'height') state.fitMode = saved;
  } catch { /* ignore */ }
}

function applyFitMode() {
  const panel = document.getElementById('imgPanel');
  if (!panel) return;
  panel.classList.toggle('fit-height', state.fitMode === 'height');
  panel.classList.toggle('fit-width', state.fitMode === 'width');
  const btn = document.getElementById('navFitBtn');
  if (btn) {
    btn.dataset.tooltip = state.fitMode === 'height' ? 'Breite einpassen' : 'H\u00f6he einpassen';
  }
}

function toggleFitMode() {
  state.fitMode = state.fitMode === 'height' ? 'width' : 'height';
  try { localStorage.setItem(LS_FIT_KEY, state.fitMode); } catch { /* ignore */ }
  applyFitMode();
  imgViewApply();
  syncLayoutOverlayPosition();
}

/* ===== localStorage ===== */

/* Entries as stored. After a run with another model the object has a new id; the
   text typed before belongs to the same object and is read under the new one. */
function parseEdits(raw) {
  return JSON.parse(raw || '[]').map(([key, edit]) => {
    const split = key.lastIndexOf(':');
    const obj = resolveObject(key.slice(0, split));
    return [obj ? obj.id + key.slice(split) : key, edit];
  });
}

function readStoredEdits() {
  try {
    // Older versions kept stored texts as well, marked as saved.
    return parseEdits(localStorage.getItem(LS_KEY)).filter(([, edit]) => !edit.saved);
  } catch { return []; }
}

function loadEditsFromStorage() {
  if (state.isLocal) state.editedTranscriptions = new Map(readStoredEdits());
}

/* Every window of the browser writes to the same list. Only the own previous
   entry leaves it, so two windows can each keep a text, even of the same page.
   Without next the entry is removed. */
function setEdit(key, next) {
  const previous = JSON.stringify([key, state.editedTranscriptions.get(key)]);
  if (next) state.editedTranscriptions.set(key, next);
  else state.editedTranscriptions.delete(key);
  const entries = readStoredEdits().filter(entry => JSON.stringify(entry) !== previous);
  if (next) entries.push([key, next]);
  notKept.delete(key);
  try { localStorage.setItem(LS_KEY, JSON.stringify(entries)); } catch { if (next) notKept.add(key); }
}

/* Page key → text last typed in this window, not merely loaded from the storage. */
const typedHere = new Map();

/* Keys of unsaved texts that a full or blocked storage did not take. */
const notKept = new Set();

/* Another window has stored or discarded a text that both had loaded. Kept here,
   it would come back as unsaved. The text of a page may also go on in the other
   window, with a newer state or other words. Then this window keeps what was typed
   in it; a text it has only loaded is an earlier version and goes. */
function dropSettledEdits({ key, oldValue, newValue }) {
  if (key !== LS_KEY || !oldValue || !newValue) return;
  const before = new Set(parseEdits(oldValue).map(entry => JSON.stringify(entry)));
  const after = parseEdits(newValue);
  const left = after.map(([k, edit]) => JSON.stringify([k, edit.transcription]));
  const pages = new Set();
  for (const [k, edit] of [...state.editedTranscriptions]) {
    if (!before.has(JSON.stringify([k, edit])) || left.includes(JSON.stringify([k, edit.transcription]))) continue;
    if (typedHere.get(k) === edit.transcription && after.some(([other]) => other === k)) {
      setEdit(k, edit);
      continue;
    }
    state.editedTranscriptions.delete(k);
    pages.add(k.slice(0, k.lastIndexOf(':')));
  }
  if (pages.has(state.currentObjectId)) showStoredState(state.currentObjectId);
}

function whereTextIsKept() {
  // Once more, because another window may have settled a text both had loaded.
  for (const [key, edit] of state.editedTranscriptions) setEdit(key, edit);
  return !notKept.size
    ? 'Dein Text ist nicht gespeichert, bleibt aber in diesem Browser.'
    : 'Dein Text ist nicht gespeichert und steht nur in diesem Fenster, weil der Browser ihn nicht ablegen konnte. Bitte kopieren, bevor du das Fenster schließt oder neu lädst.';
}

/* Indices of the pages of an object whose text is not stored yet. */
function unsavedPages(objectId) {
  return [...state.editedTranscriptions.keys()]
    .filter(key => key.startsWith(objectId + ':'))
    .map(key => Number(key.slice(objectId.length + 1)))
    .sort((a, b) => a - b);
}

/* Corrected since the object was loaded, stored or not. */
function isPageEdited(obj, i) {
  return state.editedTranscriptions.has(editKey(obj.id, i)) || obj.pages?.[i]?.original !== undefined;
}

/* ===== Data Loading ===== */

async function loadCatalog() {
  const resp = await fetch('catalog.json');
  if (!resp.ok) throw new Error('Katalog nicht gefunden');
  const data = await resp.json();
  state.catalog = data.objects || [];
  state.collections = data.collections || [];
  state.catalogMeta = data.meta || {};
  objectsById.clear();
  for (const o of state.catalog) {
    o.searchText = searchForms([o.titleClean || o.label, o.signature, o.pid, bareId(o.id), o.ingestLabel].join(' '));
    objectsById.set(o.id, o).set(bareId(o.id), o);
  }
}

const objectsById = new Map();

/* The catalogue entry for an id with or without a model name, also when the
   object has been transcribed by another model since. */
function resolveObject(id) {
  return objectsById.get(id) || objectsById.get(bareId(id));
}

function viewHash(objectId, page) {
  return `view/${bareId(objectId)}${page === undefined ? '' : `/${page + 1}`}`;
}

async function loadCollectionData(collection) {
  if (state.collectionData[collection]) return state.collectionData[collection];
  const resp = await fetch(`data/${collection}.json`);
  if (!resp.ok) throw new Error(`Sammlung '${collection}' nicht gefunden`);
  const data = await resp.json();
  state.collectionData[collection] = data;
  return data;
}

/* The catalogue is as old as its last build. The review server knows the
   review blocks of all result files. */
async function refreshCatalogStates() {
  if (!state.isLocal) return;
  try {
    const resp = await fetch('/api/states', { cache: 'no-store', signal: AbortSignal.timeout(60000) });
    const answer = await resp.json();
    if (!answer.ok) throw new Error(answer.error);
    const states = new Map(Object.entries(answer.objects).map(([id, stored]) => [bareId(id), stored]));
    for (const o of state.catalog) {
      const stored = states.get(bareId(o.id));
      setCatalogReview(o, stored?.review, stored?.openConsult || 0);
    }
  } catch {
    showToast('Der Prüfstand aus results/ konnte nicht geladen werden. Der Katalog zeigt den Stand seines letzten Aufbaus.', 12000);
  }
}

/* The built files are as old as their last build. With the review server present,
   take over text and review state from results/ when an object is opened.
   Returns whether that worked; without it the object cannot be edited, because
   nobody knows which state a correction would start from. */
async function refreshFromResults(catalogObj) {
  const detail = getObjectDetail(catalogObj);
  if (!state.isLocal || !detail) return false;
  const query = new URLSearchParams({
    object_id: catalogObj.pid.replace('o:', 'o_'), collection: catalogObj.collection,
  });
  let current;
  try {
    // The viewer is blocked while it waits.
    const resp = await fetch(`/api/object?${query}`, { cache: 'no-store', signal: AbortSignal.timeout(10000) });
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    current = await resp.json();
  } catch {
    detail.live = false;
    return false;
  }
  const shown = current.pages.map((p, i) => i + 1).filter(n => current.pages[n - 1].type !== 'color_chart');
  if (shown.join() !== detail.pages.map(p => p.page_position ?? '').join() && detail.hasTranscribedPages) {
    detail.live = false;
    detail.outdatedPages = true;
    return false;
  }
  // Seen in this window before, and changed since by someone else.
  if (detail.revision && detail.revision !== current.revision) markUnseenChange(detail);
  detail.live = true;
  takeOverState(catalogObj, detail, current);
  detail.pages.forEach((page, i) => {
    const stored = current.pages[page.page_position - 1];
    if (!stored) return;
    if (page.transcription !== stored.transcription) {
      delete page.original;
      detail.unseenPages?.add(i + 1);
      // Not in the built files yet, but needed to show what was corrected.
      page.transcription_llm ??= page.transcription;
    }
    page.transcription = stored.transcription;
    page.notes = stored.notes;
    const key = editKey(catalogObj.id, i);
    if (state.editedTranscriptions.get(key)?.transcription === stored.transcription) setEdit(key, null);
  });
  return true;
}

/* Review state as the server has just answered it. */
function takeOverState(catalogObj, detail, answer) {
  detail.revision = answer.revision;
  detail.review = answer.review;
  detail.consult = answer.consult;
  setCatalogReview(catalogObj, answer.review, answer.consult.filter(q => !q.resolved_at).length);
}

/* A change by someone else that no approval in this window has covered yet. The
   message about it is easily missed, for instance between the two clicks of a
   double click, so the next approval asks. Only an approval removes the mark. */
function markUnseenChange(detail) {
  detail.unseenPages ??= new Set();
}

function confirmUnseenChange({ unseenPages }) {
  if (!unseenPages) return true;
  const pages = [...unseenPages].sort((a, b) => a - b).join(', ');
  return confirm(`Das Objekt wurde inzwischen geändert${pages ? `, der Text auf Seite ${pages}` : ''}.\n\nHast du den aktuellen Stand geprüft und willst ihn freigeben?`);
}

/* Everything that reads or changes the stored state of an object runs one after
   the other. A second save sent before the answer to the first would name an
   outdated review state and be refused. */
const objectQueues = new Map();

function enqueue(objectId, task) {
  const run = (objectQueues.get(objectId) || Promise.resolve()).then(task);
  objectQueues.set(objectId, run.catch(() => {}));
  return run;
}

/* Revision before an own save → revision after it. A click counts for the state
   on the screen at that moment; only own saves may carry it further. */
const ownSaves = new Map();

function afterOwnSaves(objectId, revision) {
  let current = revision;
  const shown = getObjectDetail(state.catalog.find(o => o.id === objectId))?.revision;
  // A text typed back or a withdrawal leads to an earlier revision, so the chain can be a circle.
  const passed = new Set();
  while (current !== shown && !passed.has(current) && ownSaves.has(`${objectId}|${current}`)) {
    passed.add(current);
    current = ownSaves.get(`${objectId}|${current}`);
  }
  return current;
}

/* The loaded entry itself; getViewerObject() returns a merged copy. */
function getObjectDetail(catalogObj) {
  return state.collectionData[catalogObj.collection]?.objects.find(o => o.id === catalogObj.id);
}

function getViewerObject(objectId) {
  const catalogObj = state.catalog.find(o => o.id === objectId);
  if (!catalogObj) return null;
  const detail = getObjectDetail(catalogObj);
  if (!detail) return null;
  return { ...catalogObj, ...detail };
}

/* ===== Router ===== */

function parseHash() {
  const hash = location.hash.slice(1);
  if (hash === 'help') return { view: 'help' };
  if (!hash || hash.startsWith('catalog')) {
    return { view: 'catalog' };
  }
  // Former bookmarks of the knowledge view; the documents are linked from the project page
  if (/^knowledge(\/|$)/.test(hash)) return { view: 'about' };
  if (hash === 'stats') return { view: 'stats' };
  if (hash === 'about') return { view: 'about' };
  const m = hash.match(/^view\/(.+?)(?:\/(\d+))?$/);
  if (m) return { view: 'viewer', objectId: m[1], page: m[2] ? parseInt(m[2], 10) - 1 : null };
  return { view: 'catalog' };
}

function navigate(hash) {
  if (location.hash === '#' + hash || (!location.hash && !hash)) return;
  location.hash = hash;
}

function buildCatalogHash() {
  const params = new URLSearchParams();
  for (const def of FILTER_DEFS) {
    if (state.filters[def.key]) params.set(def.param, state.filters[def.key]);
  }
  if (state.searchQuery) params.set('q', state.searchQuery);
  if (state.sortField !== 'collection') params.set('sort', state.sortField);
  if (!state.sortAsc) params.set('asc', '0');
  if (state.catalogPage > 0) params.set('page', String(state.catalogPage + 1));
  const qs = params.toString();
  return qs ? 'catalog?' + qs : '';
}

/* An address with a query shows exactly what it names. Filters it leaves out are
   off, otherwise a link would show another set than the one it stands for.
   Without a query the list stays as it was. */
function parseCatalogParams(hash) {
  const qIdx = hash.indexOf('?');
  if (qIdx === -1) return;
  const params = new URLSearchParams(hash.slice(qIdx + 1));
  for (const def of FILTER_DEFS) state.filters[def.key] = params.get(def.param) || '';
  // legacy URL params
  if (params.get('review') === '1') state.filters.reviewStatus = 'priority';
  if (params.has('konvolut')) state.filters.unit = params.get('konvolut');
  const legacyReview = { gt_verified: 'human_verified', llm_ok: 'unchecked', needs_review: 'priority' };
  if (legacyReview[state.filters.reviewStatus]) state.filters.reviewStatus = legacyReview[state.filters.reviewStatus];
  state.searchQuery = params.get('q') || '';
  const sort = params.get('sort') || 'collection';
  state.sortField = sort === 'needsReview' ? 'status' : sort;
  state.sortAsc = params.get('asc') !== '0';
  state.catalogPage = Math.max(0, (parseInt(params.get('page'), 10) || 1) - 1);
}

function restoreFilterUI() {
  document.getElementById('searchInput').value = state.searchQuery;
  updateFilterOptions();
  for (const def of FILTER_DEFS) {
    const el = document.getElementById(def.elementId);
    el.classList.toggle('catalog__filter--active', !!el.value);
  }
  renderActiveFilters();
}

function updateCatalogURL() {
  const newHash = buildCatalogHash();
  const currentHash = location.hash.slice(1);
  if (currentHash !== newHash) {
    history.replaceState(null, '', '#' + newHash);
  }
  // For the way back from an object that has been reloaded.
  try { sessionStorage.setItem(SS_CATALOG_KEY, newHash); } catch { /* ignore */ }
}

function route() {
  saveCurrentEdit(); // the address can change while a text is being typed
  hideTooltip();
  if (document.body.classList.contains('view-catalog')) state.catalogScroll = window.scrollY;
  const r = parseHash();
  if (r.view !== 'catalog' && !(r.view === 'viewer' && resolveObject(r.objectId)?.id === state.currentObjectId)) {
    window.scrollTo(0, 0);
  }
  if (r.view === 'viewer') {
    showViewer(r.objectId, r.page);
  } else if (r.view === 'about') {
    showAbout();
  } else if (r.view === 'stats') {
    showStatsPage();
  } else if (r.view === 'help') {
    showHelp();
  } else {
    parseCatalogParams(location.hash.slice(1));
    restoreFilterUI();
    showCatalog();
    renderCatalog();
    restoreCatalogPlace();
  }
}

function resetDiffMode() {
  if (!state.diffMode) return;
  state.diffMode = false;
  const diffPanel = document.getElementById('diffPanel');
  const textPanel = document.getElementById('textPanel');
  const labelRight = document.getElementById('panelLabelRight');
  const diffBtn = document.getElementById('diffBtn');
  if (diffPanel) diffPanel.classList.add('is-hidden');
  if (textPanel) textPanel.classList.remove('is-hidden');
  if (labelRight) labelRight.textContent = 'Transkription';
  setPressed(diffBtn, false);
}

function setPressed(button, on) {
  button.classList.toggle('active', on);
  button.setAttribute('aria-pressed', String(on));
}

function showCatalog() {
  renderStats(); // approvals since the last visit
  document.body.className = 'view-catalog';
  document.title = 'SZD-HTR — Katalog';
  state.returnTo = state.currentObjectId;
  state.currentObjectId = null;
  state.editMode = false;
  resetDiffMode();
}

/* Back from an object the list stands where it was, on the object just left. */
function restoreCatalogPlace() {
  const row = state.returnTo && document.querySelector(`#catalogBody tr[data-id="${CSS.escape(state.returnTo)}"]`);
  if (!row) {
    document.getElementById('searchInput').focus();
    return;
  }
  window.scrollTo(0, state.catalogScroll);
  row.querySelector('a').focus({ preventScroll: true });
  const { top, bottom } = row.getBoundingClientRect();
  if (top < 60 || bottom > innerHeight) row.scrollIntoView({ block: 'center' });
}

/* page is null when the address names none. */
async function showViewer(address, page) {
  const catalogObj = resolveObject(address);
  const objectId = catalogObj?.id || address;
  document.body.className = 'view-viewer';
  state.currentObjectId = objectId;
  state.currentPage = page ?? 0;
  state.editMode = false;
  resetDiffMode();

  const viewer = document.getElementById('viewer');
  // Until the object is loaded the previous one is on the screen, while the
  // buttons and the address already mean the new one.
  viewer.inert = state.isLocal && !!catalogObj;
  if (!catalogObj) {
    showNoObject('Objekt nicht gefunden', 'Unter dieser Adresse steht kein Objekt im <a class="viewer__meta-link" href="#catalog">Katalog</a>.');
    return;
  }

  try {
    await openObject(catalogObj, page === null);
  } finally {
    // Another object may be loading by now.
    if (state.currentObjectId === objectId) viewer.inert = false;
  }
}

/* The class hides the parts of the previous object. The panels stay in the
   document, because the next object is rendered into them. */
function showNoObject(title, html) {
  document.body.classList.add('view-viewer--unknown');
  document.title = `SZD-HTR — ${title}`;
  document.getElementById('viewerMeta').innerHTML = `<h1 class="viewer__meta-title">${title}</h1><p>${html}</p>`;
}

async function openObject(catalogObj, atFirstText) {
  const objectId = catalogObj.id;
  document.title = `SZD-HTR — ${catalogObj.titleClean || catalogObj.label}`;

  // Load collection data if needed
  if (!state.collectionData[catalogObj.collection]) {
    document.getElementById('viewerPanels').classList.add('loading-data');
    try {
      await loadCollectionData(catalogObj.collection);
    } catch {
      document.getElementById('viewerPanels').classList.remove('loading-data');
      if (state.currentObjectId === objectId) {
        showNoObject('Objekt nicht geladen', 'Die Daten der Sammlung konnten nicht geladen werden. Bitte die Seite neu laden oder zurück zum <a class="viewer__meta-link" href="#catalog">Katalog</a>.');
      }
      return;
    }
    document.getElementById('viewerPanels').classList.remove('loading-data');
  }

  await enqueue(objectId, () => refreshFromResults(catalogObj));
  if (state.currentObjectId !== objectId) return;

  const pages = getViewerObject(objectId)?.pages || [];
  const asked = state.currentPage;
  if (atFirstText) {
    state.currentPage = Math.max(0, pages.findIndex(p => !p.type || p.type === 'content'));
  } else {
    // An address can name a page the object does not have.
    state.currentPage = Math.min(Math.max(asked, 0), Math.max(pages.length - 1, 0));
  }
  if (state.currentPage !== asked) {
    history.replaceState(null, '', '#' + viewHash(objectId, state.currentPage));
  }

  renderViewerMeta(getViewerObject(objectId) || catalogObj);
  renderViewerNav();
  renderViewerPage();
  updateEditButtons();
  requestAnimationFrame(() => document.getElementById('viewerMeta')?.focus());
}

/* ===== About ===== */

async function showAbout() {
  document.body.className = 'view-about';
  document.title = 'SZD-HTR \u2014 Projekt';
  state.currentObjectId = null;
  state.editMode = false;
  resetDiffMode();

  const el = document.getElementById('aboutContent');
  if (!state.aboutHtml) {
    try {
      const resp = await fetch('data/about.json');
      if (!resp.ok) throw new Error('About data not found');
      state.aboutHtml = (await resp.json()).html;
    } catch {
      el.innerHTML = '<p>Die Projektbeschreibung konnte nicht geladen werden. Sie steht in der <a href="https://github.com/chpollin/szd-htr-ocr-pipeline#readme">README auf GitHub</a>.</p>';
      return;
    }
  }
  el.innerHTML = state.aboutHtml;
}

/* ===== Review / Quality Signals ===== */

function renderReviewCell(obj) {
  return reviewBadge(obj) + consultBadge(obj) + reasonChips(obj);
}

function consultBadge(obj) {
  if (!obj.openConsult) return '';
  const label = obj.openConsult === 1 ? 'Rückfrage offen' : `${Number(obj.openConsult)} Rückfragen offen`;
  return ` <span class="badge-review badge-consult" data-tooltip="Eine Stelle wartet auf jemanden, der die Handschrift kennt. Der Prüfstatus des Objekts gilt unabhängig davon">${label}</span>`;
}

function reviewBadge(obj) {
  if (isReviewerUnrecorded(obj)) {
    return `<span class="badge-review badge-review-unrecorded" data-tooltip="${escapeHtml(REVIEWER_UNRECORDED_TIP)}">${escapeHtml(REVIEWER_UNRECORDED_LABEL)}</span>`;
  }
  if (isHumanChecked(obj)) {
    const badge = obj.reviewStatus === 'gt_verified'
      ? '<span class="badge-review badge-review-verified" data-tooltip="Zeichengenau gegen das Faksimile geprüft, Referenz für die Fehlerrate">Mensch-geprüft, Ground Truth</span>'
      : '<span class="badge-review badge-review-approved" data-tooltip="Von einem Menschen am Faksimile gegengelesen und bei Bedarf korrigiert">Mensch-geprüft</span>';
    if (!obj.correctedSinceApproval) return badge;
    const lapsed = obj.groundTruthLapsed ? ' Die Bestätigung als Ground Truth gilt nicht mehr und braucht ein neues GT Verify.' : '';
    return `${badge} <span class="badge-review badge-review-corrected" data-tooltip="Nach der Freigabe wurde Text korrigiert. Die Freigabe bleibt, für den neuen Text steht sie noch aus.${lapsed}">danach korrigiert</span>`;
  }
  if (isAgentChecked(obj)) {
    return `<span class="badge-review badge-review-auto" data-tooltip="Bild-Text-Vergleich durch einen Claude-Vision-Agenten. Kann stimmen, ersetzt aber keine menschliche Prüfung">Agent-geprüft</span>`;
  }
  if (obj.needsReview === undefined) return '';
  if (obj.needsReview) {
    return `<span class="badge-review badge-review-unchecked" data-tooltip="Ungeprüft, zuerst sichten. Ein Qualitätssignal hat angeschlagen">Ungeprüft <span class="status-flag" role="img" aria-label="zuerst sichten">⚠</span></span>`;
  }
  return `<span class="badge-review badge-review-unchecked" data-tooltip="Nur Pipeline-Selbsteinschätzung, noch von niemandem geprüft">Ungeprüft</span>`;
}

/* Quality signals as visible chips, not just a tooltip: the triage list has to
   be readable without hovering. Each chip filters the catalog by that signal. */
function reasonChips(obj) {
  const reasons = obj.needsReviewReasons || [];
  if (reasons.length === 0) return '';
  const chips = reasons.map(r => {
    const label = REASON_SHORT_LABELS[r] || REASON_LABELS[r] || r;
    const tip = REASON_TOOLTIPS[r] || REASON_LABELS[r] || r;
    return `<button type="button" class="reason-chip" data-reason="${escapeHtml(r)}" data-tooltip="${escapeHtml(tip)}. Klicken, um nur dieses Signal zu zeigen">${escapeHtml(label)}</button>`;
  }).join('');
  return `<span class="reason-chips">${chips}</span>`;
}

/* ===== Stats Dashboard ===== */

function renderStats() {
  const el = document.getElementById('catalogStats');
  if (state.catalog.length === 0) return;
  const wasOpen = !!document.querySelector('#statsDetails.open');

  const total = state.catalog.length;
  const perCol = countBy(state.catalog, o => o.collection);
  const perGroup = countBy(state.catalog, o => o.classification || o.groupLabel || '?');
  const perConfidence = countBy(state.catalog, o => o.confidence);
  const perConsensus = countBy(state.catalog, o => o.consensusCategory);
  const sum = key => state.catalog.reduce((n, o) => n + (Number(o[key]) || 0), 0);
  const totalChars = state.catalog.reduce((n, o) => n + (o.verification?.totalChars || 0), 0);
  const count = value => state.catalog.filter(o => reviewStatusPredicate(o, value)).length;
  const num = n => n.toLocaleString('de');
  const item = (n, label) => `<span class="catalog__stats-bar-item"><strong>${num(n)}</strong> ${escapeHtml(label)}</span>`;

  const colChips = state.collections.map(c =>
    `<span class="catalog__stats-chip"><strong>${num(perCol.get(c) || 0)}</strong> ${escapeHtml(collectionLabel(c))}</span>`
  ).join('');
  const groupItems = [...perGroup].sort((a, b) => b[1] - a[1]).map(([g, n]) => item(n, g)).join('');
  const confItems = [['high', 'clean'], ['medium', 'some'], ['low', 'many']]
    .filter(([c]) => perConfidence.has(c))
    .map(([c, cls]) => `<span class="catalog__stats-bar-item"><span class="badge badge-markers-${cls}">${num(perConfidence.get(c))}</span> ${CONFIDENCE_LABELS[c]}</span>`)
    .join('');

  const pages = sum('pageCount');
  const blank = sum('blankPages');
  const pageItems = item(pages, 'Seiten') + item(sum('contentPages'), 'mit Text')
    + item(blank, 'leer oder ohne Antwort des Modells') + item(totalChars, 'Zeichen');

  const compared = [...perConsensus.values()].reduce((a, b) => a + b, 0);
  const consItems = [...perConsensus].map(([cat, n]) => item(n, CONSENSUS_LABELS[cat] || cat)).join('');

  const priority = count('priority');
  const segments = [
    { value: 'unchecked', label: 'Ungeprüft', cls: 'curation-seg--unreviewed', tip: `Nur Selbsteinschätzung des Modells. ${priority} davon sind nach den Qualitätssignalen zuerst zu sichten` },
    { value: 'agent_verified', label: 'Agent-geprüft', cls: 'curation-seg--agent', tip: 'Ein Claude-Vision-Agent hat Bild und Text verglichen. Kann stimmen, ersetzt aber keine menschliche Prüfung' },
    { value: 'reviewer_unrecorded', label: REVIEWER_UNRECORDED_LABEL, cls: 'curation-seg--unrecorded', tip: REVIEWER_UNRECORDED_TIP },
    { value: 'human_verified', label: 'Mensch-geprüft', cls: 'curation-seg--approved', tip: 'Von einem Menschen am Faksimile gegengelesen und bei Bedarf korrigiert' },
  ].map(s => ({ ...s, count: count(s.value) })).filter(s => s.count > 0);
  const share = s => `${(s.count / total * 100).toLocaleString('de', { maximumFractionDigits: 1 })} %`;
  const curationBlock = state.hasReviewData ? `
    <div class="catalog__stats-curation">
      <h2 class="catalog__stats-section-label">Prüfstand</h2>
      <div class="curation-bar" aria-hidden="true">${segments.map(s =>
        `<span class="curation-seg ${s.cls}" style="flex:${s.count}" data-tooltip="${escapeHtml(`${s.label}: ${num(s.count)} (${share(s)})`)}"></span>`).join('')}</div>
      <div class="curation-legend">${segments.map(s => `<a class="curation-legend-item" href="#catalog?review_status=${s.value}" data-tooltip="${escapeHtml(s.tip)}">
          <span class="curation-legend-swatch ${s.cls}"></span>
          <strong>${num(s.count)}</strong>
          <span class="curation-legend-label">${escapeHtml(s.label)}</span>
          <span class="curation-legend-pct">${share(s)}</span>
        </a>`).join('')}</div>
    </div>` : '';

  el.innerHTML = `${curationBlock}
    <div class="catalog__stats-summary">
      <span class="catalog__stats-total">${num(total)} Objekte</span>
      <div class="catalog__stats-chips">${colChips}</div>
      <button type="button" class="catalog__stats-toggle" id="statsToggle" aria-expanded="false" aria-controls="statsDetails"></button>
    </div>
    <div class="catalog__stats-details" id="statsDetails">
      <div class="catalog__stats-section">
        <div class="catalog__stats-section-label">Seiten und Umfang</div>
        <div class="catalog__stats-bar">${pageItems}</div>
      </div>
      <div class="catalog__stats-section">
        <div class="catalog__stats-section-label">Nach Typ</div>
        <div class="catalog__stats-bar">${groupItems}</div>
      </div>
      <div class="catalog__stats-section">
        <div class="catalog__stats-section-label">Selbsteinschätzung des Modells</div>
        <div class="catalog__stats-bar">${confItems}</div>
      </div>
      ${compared ? `<div class="catalog__stats-section">
        <div class="catalog__stats-section-label" tabindex="0" data-tooltip="Ein zweites Modell hat dieselben Scans unabhängig transkribiert. Verglichen wird, wie weit die beiden Texte übereinstimmen, bei vielen Objekten nur auf den ersten Seiten. Das ist keine Prüfung am Faksimile">Modellkonsensus <span class="info-mark" aria-hidden="true">ⓘ</span></div>
        <div class="catalog__stats-bar">${item(compared, `von ${num(total)} Objekten mit einem zweiten Modell verglichen`)}${consItems}</div>
      </div>` : ''}
    </div>`;
  toggleStatsDetails(wasOpen);
  el.classList.remove('is-hidden');
}

function toggleStatsDetails(open) {
  const toggle = document.getElementById('statsToggle');
  document.getElementById('statsDetails').classList.toggle('open', open);
  toggle.innerHTML = open ? 'Weniger &#9652;' : 'Details &#9662;';
  toggle.setAttribute('aria-expanded', String(open));
}

/* ===== Catalog Rendering ===== */

/* Order of the shown status, least checked first. */
function statusRank(o) {
  if (isReviewerUnrecorded(o)) return 3;
  if (isHumanChecked(o)) return o.correctedSinceApproval ? 4 : o.reviewStatus === 'gt_verified' ? 6 : 5;
  if (isAgentChecked(o)) return 2;
  return o.needsReview ? 0 : 1;
}

function applyFilters() {
  let list = state.catalog;

  for (const def of FILTER_DEFS) {
    const v = state.filters[def.key];
    if (v) list = list.filter(o => def.predicate(o, v));
  }
  if (state.searchQuery) {
    const words = foldText(state.searchQuery).split(/\s+/).filter(Boolean);
    list = list.filter(o => words.every(word => o.searchText.includes(word)));
  }

  // Sort
  const field = state.sortField;
  const dir = state.sortAsc ? 1 : -1;
  const getValue = (o) => {
    if (field === 'classification') {
      return o.classification || o.groupLabel || '';
    }
    if (field === 'status') return statusRank(o);
    return o[field] ?? '';
  };
  list = [...list].sort((a, b) => {
    const va = getValue(a);
    const vb = getValue(b);
    if (typeof va === 'number') return (va - vb) * dir;
    return String(va).toLowerCase().localeCompare(String(vb).toLowerCase(), 'de') * dir;
  });

  state.filteredObjects = list;
}

/* Texts the server has not taken yet are easily forgotten once their object is left. */
function renderUnsavedNotice() {
  const ids = new Set([...state.editedTranscriptions.keys()].map(key => key.slice(0, key.lastIndexOf(':'))));
  const el = document.getElementById('unsavedNotice');
  el.classList.toggle('is-hidden', !state.isLocal || !ids.size);
  el.innerHTML = `Nicht gespeicherte Texte in diesem Browser: ${[...ids].map(id => {
    const obj = state.catalog.find(o => o.id === id);
    const page = unsavedPages(id)[0];
    return obj ? `<a href="#${escapeHtml(viewHash(id, page))}">${escapeHtml(obj.titleClean || obj.label)}</a>` : escapeHtml(id);
  }).join(', ')}`;
}

function renderCatalog() {
  renderUnsavedNotice();
  applyFilters();

  const total = state.filteredObjects.length;
  const totalPages = Math.max(1, Math.ceil(total / ITEMS_PER_PAGE));
  if (state.catalogPage >= totalPages) state.catalogPage = totalPages - 1;
  if (state.catalogPage < 0) state.catalogPage = 0;

  const start = state.catalogPage * ITEMS_PER_PAGE;
  const pageItems = state.filteredObjects.slice(start, start + ITEMS_PER_PAGE);

  const tbody = document.getElementById('catalogBody');
  const empty = document.getElementById('catalogEmpty');

  if (total === 0) {
    tbody.innerHTML = '';
    empty.classList.remove('is-hidden');
    document.querySelector('.catalog__table-wrap').classList.add('is-hidden');
  } else {
    empty.classList.add('is-hidden');
    document.querySelector('.catalog__table-wrap').classList.remove('is-hidden');

    let html = '';
    for (const obj of pageItems) {
      const titleFull = escapeHtml(obj.titleClean || obj.label);
      const ingestTip = ingestInfo(obj.ingestLabel)
        || `Lieferung ${obj.ingestLabel}${obj.pidStatus ? ', noch nicht im GAMS (Platzhalter-PID)' : ''}`;
      const ingestBadge = obj.ingestLabel
        ? `<span class="badge-ingest" data-tooltip="${escapeHtml(ingestTip)}">${escapeHtml(obj.ingestLabel)}</span>`
        : '';
      const unclear = (obj.needsReviewReasons || []).includes('page_assignment_unclear');
      const pagesTip = `${obj.contentPages || 0} Seiten mit Text, ${obj.blankPages || 0} ${unclear ? 'leer oder ohne Antwort des Modells' : 'leer'}`;
      html += `<tr data-id="${escapeHtml(obj.id)}">
        <td class="col-thumb">${obj.thumbnail && (state.isLocal || !obj.thumbnail.startsWith('/local-image/')) ? `<img src="${escapeHtml(obj.thumbnail)}" loading="lazy" alt="">` : ''}</td>
        <td class="col-title" data-tooltip="${escapeHtml(obj.title)}">${ingestBadge}<a href="#${escapeHtml(viewHash(obj.id))}">${titleFull}</a></td>
        <td class="col-sig">${escapeHtml(obj.signature)}</td>
        <td class="col-pid">${escapeHtml(obj.pid)}</td>
        <td class="col-collection">${escapeHtml(collectionLabel(obj.collection))}</td>
        <td class="col-group"${obj.objecttyp ? ` data-tooltip="${escapeHtml(obj.objecttyp)}"` : ''}>${escapeHtml(obj.classification || obj.groupLabel)} <span class="cell-sub" data-tooltip="${escapeHtml(pagesTip)}">${escapeHtml(obj.pageCount || '?')} S.</span></td>
        <td class="col-lang">${escapeHtml(obj.lang)}</td>
        <td class="col-review">${renderReviewCell(obj)}</td>
      </tr>`;
    }
    tbody.innerHTML = html;
  }

  // Pagination
  const info = document.getElementById('paginationInfo');
  const endIdx = Math.min(start + ITEMS_PER_PAGE, total);
  info.textContent = total > 0 ? `${start + 1}–${endIdx} von ${total}` : '';

  const prev = document.getElementById('prevPage');
  const next = document.getElementById('nextPage');
  const focused = document.activeElement;
  prev.disabled = state.catalogPage === 0;
  next.disabled = state.catalogPage >= totalPages - 1;
  // A button that has just been switched off would drop the keyboard focus.
  if (focused === prev && prev.disabled) next.focus();
  if (focused === next && next.disabled) prev.focus();

  const pagesEl = document.getElementById('paginationPages');
  pagesEl.textContent = total > 0 ? `Seite ${state.catalogPage + 1} / ${totalPages}` : '';

  updateFilterOptions();

  // Highlight active selects + render filter chips
  for (const def of FILTER_DEFS) {
    const el = document.getElementById(def.elementId);
    el.classList.toggle('catalog__filter--active', !!el.value);
  }
  renderResultCount(total);
  renderActiveFilters();

  // Sort indicators
  document.querySelectorAll('.catalog__table th[data-sort]').forEach(th => {
    const field = th.dataset.sort;
    const arrow = th.querySelector('.sort-arrow');
    if (!arrow) return;
    const isSorted = field === state.sortField;
    th.classList.toggle('sorted', isSorted);
    arrow.textContent = isSorted ? (state.sortAsc ? '\u25B4' : '\u25BE') : '\u25B4';
    if (isSorted) {
      th.setAttribute('aria-sort', state.sortAsc ? 'ascending' : 'descending');
    } else {
      th.removeAttribute('aria-sort');
    }
  });

  updateCatalogURL();
}

/* Three statuses (operator decision 2026-06-10): human-checked counts as
   verified and ground-truth-capable; "priority" is a triage hint within
   unchecked, not a status. Stored review.status values stay unchanged. */
const REVIEW_STATUS_LABELS = { human_verified: 'Mensch-gepr\u00fcft', reviewer_unrecorded: REVIEWER_UNRECORDED_LABEL, agent_verified: 'Agent-gepr\u00fcft', unchecked: 'Ungepr\u00fcft', unflagged: 'Ungepr\u00fcft, ohne Signal', priority: 'Zuerst sichten', corrected: 'Nach der Freigabe korrigiert', consult: 'R\u00fcckfrage offen' };

/* Trefferzahl ueber der Tabelle. Ungefiltert nur die Gesamtzahl, gefiltert
   zusaetzlich der Bezug darauf ("340 von 2.486 Objekten") — ohne den Bezug
   laesst sich nicht einschaetzen, wie stark ein Filter greift. */
function renderResultCount(total) {
  const el = document.getElementById('resultCount');
  if (!el) return;

  const all = state.catalog.length;
  const isFiltered = !!state.searchQuery || FILTER_DEFS.some(def => !!state.filters[def.key]);
  const n = (x) => x.toLocaleString('de-DE');
  const noun = (x) => (x === 1 ? 'Objekt' : 'Objekte');

  el.classList.toggle('catalog__result-count--empty', total === 0);

  if (total === 0) {
    el.textContent = 'Keine Treffer';
  } else if (isFiltered) {
    // Dativ: "von 2.452 Objekten"
    el.innerHTML = `${n(total)} <span class="count-total">von ${n(all)} ${all === 1 ? 'Objekt' : 'Objekten'}</span>`;
  } else {
    el.textContent = `${n(total)} ${noun(total)}`;
  }
}

function renderActiveFilters() {
  const el = document.getElementById('activeFilters');
  if (!el) return;
  const chips = [];
  if (state.searchQuery) {
    chips.push({ key: 'search', label: `\u201E${state.searchQuery}\u201C` });
  }
  for (const def of FILTER_DEFS) {
    const v = state.filters[def.key];
    if (v) {
      chips.push({
        key: def.key,
        label: def.chipLabel(v),
        title: def.chipTitle ? def.chipTitle(v) : '',
      });
    }
  }
  const hadFocus = el.contains(document.activeElement);
  if (chips.length === 0) {
    el.innerHTML = '';
    if (hadFocus) document.getElementById('searchInput').focus();
    return;
  }
  let html = chips.map(c => {
    const tip = c.title ? `${escapeHtml(c.title)}. Klicken entfernt den Filter` : 'Filter entfernen';
    return `<button type="button" class="catalog__filter-chip" data-filter="${c.key}" data-tooltip="${tip}">${escapeHtml(c.label)} <span class="catalog__filter-chip-x" aria-hidden="true">\u00d7</span></button>`;
  }).join('');
  if (chips.length > 1) {
    html += `<button type="button" class="catalog__filter-chip catalog__filter-chip--reset" data-filter="reset-all">Alle zur\u00fccksetzen</button>`;
  }
  el.innerHTML = html;
  if (hadFocus) el.querySelector('button').focus();
}

/* Rebuild all filter dropdowns from FILTER_DEFS: narrow the option source
   by dependsOn, fill options, apply visibility, restore selection (reset
   state if the value vanished from the options). */
function updateFilterOptions() {
  for (const def of FILTER_DEFS) {
    const sel = document.getElementById(def.elementId);
    if (!sel) continue;

    let opts = [];
    if (def.options) {
      let source = state.catalog;
      for (const depKey of def.dependsOn) {
        const dep = FILTER_DEFS.find(d => d.key === depKey);
        const v = state.filters[depKey];
        if (dep && v) source = source.filter(o => dep.predicate(o, v));
      }
      opts = def.options(source);

      const placeholder = sel.options[0];
      if (def.emptyLabel) placeholder.textContent = def.emptyLabel();
      sel.innerHTML = '';
      sel.appendChild(placeholder);
      for (const opt of opts) {
        const el = document.createElement('option');
        el.value = opt.value;
        el.textContent = opt.label;
        if (opt.title) el.title = opt.title;
        sel.appendChild(el);
      }
      // reset if the value vanished from the options
      if (state.filters[def.key] && !opts.some(o => o.value === state.filters[def.key])) {
        state.filters[def.key] = '';
      }
    }

    sel.classList.toggle('is-hidden', !def.visible(opts));
    sel.value = state.filters[def.key];
  }
}

/* ===== Viewer Rendering ===== */

function renderViewerMeta(obj) {
  const gamsUrl = GAMS_BASE + obj.pid;
  const meta = document.getElementById('viewerMeta');
  meta.innerHTML = `
    <div class="viewer__meta-item">
      <h1 class="viewer__meta-title">${escapeHtml(obj.titleClean || obj.label)}</h1>
    </div>
    <div class="viewer__meta-item">
      <span class="viewer__meta-label">Sig.</span>
      <span class="viewer__meta-value">${escapeHtml(obj.signature)}</span>
    </div>
    ${obj.unit && obj.unit !== obj.signature && hasUnitTerm(obj.collection) ? `
    <div class="viewer__meta-item">
      <span class="viewer__meta-label">${escapeHtml(unitTerm(obj.collection))}</span>
      <a class="viewer__meta-link" href="#catalog?collection=${encodeURIComponent(obj.collection)}&unit=${encodeURIComponent(obj.unit)}" data-tooltip="Alle Objekte aus ${escapeHtml(obj.unit)} im Katalog zeigen">${escapeHtml(obj.unit)}</a>
    </div>` : ''}
    <div class="viewer__meta-item">
      <a class="viewer__meta-link" href="${escapeHtml(gamsUrl)}" target="_blank" rel="noopener">${escapeHtml(obj.pid)}</a>
    </div>`;
}

/* The model sent nothing for this scan and the page was filled up. Neither a
   model nor a human has said that it is blank. */
function isUnanswered(page) {
  return /^Leerseite \(automatisch erg(ae|ä)nzt\)/.test(page?.notes || '') && !page.transcription?.trim();
}

/* Comparison data of a shown page. Consensus pages count every scan, the viewer
   leaves out colour charts. */
function comparedPage(consensus, page, i) {
  const index = (page?.page_position ?? i + 1) - 1;
  return consensus.pages?.find(p => p.page === index);
}

function wasCompared(p) {
  return !!p && p.agreement !== 'skipped' && !!(p.transcription_a || p.transcription_b);
}

/* What the comparison of the object measured, and on how many of its pages. */
function consensusSummary(obj) {
  const { consensus } = obj;
  if (!consensus) return null;
  const compared = obj.pages.filter((p, i) => wasCompared(comparedPage(consensus, p, i))).length;
  if (!compared) return null;
  const hidden = consensus.pages.filter(wasCompared).length - compared;
  // Two early files carry no effective value.
  const cer = percent(consensus.content_pages ? consensus.effective_cer : consensus.overall_cer);
  const total = obj.pages.length;
  const scope = `CER ${cer} auf ${compared} von ${total} ${total === 1 ? 'Seite' : 'Seiten'}`;
  return {
    cls: consensus.category.replace('consensus_', ''),
    label: CONSENSUS_LABELS[consensus.category] || consensus.category,
    cer,
    scope,
    tip: `${CONSENSUS_TOOLTIPS[consensus.category] || 'Vergleich zweier Modelle'}. Gemessen ist die Zeichenabweichung (CER) zwischen den Texten zweier Modelle: ${scope}${hidden > 0 ? `, dazu ${hidden} ausgeblendete Aufnahme${hidden > 1 ? 'n' : ''}` : ''}. Das sagt nichts darüber, ob der Text stimmt`,
  };
}

function renderViewerContext(obj) {
  const ctx = document.getElementById('viewerContext');
  if (!ctx) return;
  const v = obj.verification || {};
  const pi = PROMPT_INFO[obj.group];

  // Notes (per-page) and confidence notes (per-object)
  const page = (obj.pages || [])[state.currentPage];
  const pageNotes = isUnanswered(page) ? '' : page?.notes || '';
  const confNotes = obj.confidenceNotes || '';

  // Document info
  const docItems = [
    escapeHtml(collectionLabel(obj.collection)),
    escapeHtml(obj.classification || obj.groupLabel),
    pi ? `<span class="badge badge-prompt" tabindex="0" data-tooltip="${escapeHtml(pi.tip)}">Prompt ${pi.letter}</span>` : '',
    escapeHtml(obj.lang),
    `<span class="viewer__ctx-model">${escapeHtml(obj.model)}</span>`,
  ].filter(Boolean).map(item => `<span>${item}</span>`).join(', ');

  // Quality
  const uncertain = v.uncertainCount || 0;
  const illegible = v.illegibleCount || 0;
  const qualItems = [];

  qualItems.push(reviewBadge(obj) + consultBadge(obj));

  // Markers
  if (uncertain > 0 || illegible > 0) {
    const parts = [];
    if (uncertain > 0) parts.push(`${uncertain}\u00d7[?]`);
    if (illegible > 0) parts.push(`${illegible}\u00d7[...]`);
    const cls = (uncertain + illegible) >= 3 ? 'badge-markers-many' : 'badge-markers-some';
    qualItems.push(`<span class="badge badge-markers ${cls}">${parts.join(', ')}</span>`);
  }

  // Volume
  // Counted here, because the quality signals describe the text before a correction.
  const texts = (obj.pages || []).map(p => p.transcription || '');
  const chars = texts.reduce((n, text) => n + text.length, 0);
  if (chars) {
    const words = texts.reduce((n, text) => n + (text.match(/\S+/g) || []).length, 0);
    qualItems.push(`<span class="viewer__ctx-dim">${chars.toLocaleString('de')} Zeichen, ${words.toLocaleString('de')} Wörter</span>`);
  }

  if (obj.hiddenTextPages) {
    const n = obj.hiddenTextPages.length;
    qualItems.push(`<span class="viewer__ctx-dim">${n === 1 ? 'Aufnahme' : 'Aufnahmen'} ${escapeHtml(obj.hiddenTextPages.join(', '))} mit Farbkarte und Text ausgeblendet</span>`);
  }

  // Consensus
  const consensus = consensusSummary(obj);
  const consHtml = consensus
    ? `<span class="badge badge-consensus badge-consensus-${escapeHtml(consensus.cls)}" tabindex="0" data-tooltip="${escapeHtml(consensus.tip)}">Modellkonsensus: ${escapeHtml(consensus.label)}, ${escapeHtml(consensus.scope)}</span>`
    : '';

  // Review info
  let reviewHtml = '';
  // The stored name of an unrecorded review was set by the tool, so the badge
  // above is the whole statement and no name is shown.
  if (obj.review?.status && !isReviewerUnrecorded(obj)) {
    reviewHtml = `<span class="viewer__ctx-dim">${isAgentChecked(obj) ? 'Geprüft von' : 'Freigegeben von'} ${escapeHtml(obj.review.reviewed_by || '?')}${obj.review.reviewed_at ? ', ' + new Date(obj.review.reviewed_at).toLocaleDateString('de-AT') : ''}</span>`;
  }

  // Build notes section
  let notesHtml = '';
  if (pageNotes || confNotes) {
    const parts = [];
    if (pageNotes) parts.push(`<div><strong>Notiz des Modells zur Seite:</strong> ${escapeHtml(pageNotes)}</div>`);
    if (confNotes && confNotes !== pageNotes) parts.push(`<div><strong>Selbsteinschätzung des Modells zum Objekt:</strong> ${escapeHtml(confNotes)}</div>`);
    notesHtml = `<div class="viewer__ctx-notes">${parts.join('')}</div>`;
  }

  renderQueries(obj);
  ctx.innerHTML = `
    ${notesHtml}
    <div class="viewer__ctx-row">
      <span>${docItems}</span>
      ${consHtml ? `<span class="viewer__ctx-section">${consHtml}</span>` : ''}
      ${reviewHtml ? `<span class="viewer__ctx-section">${reviewHtml}</span>` : ''}
    </div>
    <div class="viewer__ctx-row">
      ${qualItems.join(' ')}
    </div>`;
}

function renderViewerNav() {
  const obj = getViewerObject(state.currentObjectId);
  if (!obj) return;

  const pages = obj.pages || [];
  const total = pages.length;

  const qs = obj.quality_signals;
  const page = pages[state.currentPage];
  // The signal counts every scan, the viewer leaves out colour charts.
  const isAnomaly = (qs?.page_length_anomalies || []).includes((page?.page_position ?? state.currentPage + 1) - 1);
  const anomalyMark = isAnomaly ? ' <span class="viewer__page-anomaly" tabindex="0" role="img" aria-label="Auffällige Seitenlänge" data-tooltip="Die Textlänge dieser Seite weicht stark von der mittleren Seitenlänge des Objekts ab">⚠</span>' : '';

  let typeBadge = '';
  // Scans sent to the model but returned without text (quality_signals UNTRANSCRIBED_PREFIXES)
  const untranscribed = /^(Chunk-Fehler|Nicht transkribiert)/.test(page?.notes || '');
  if (untranscribed) typeBadge = ' <span class="badge-page-type badge-page-missing" tabindex="0" data-tooltip="Dieser Scan kam ohne Transkription zurück. Er ist nicht leer, sondern ungelesen und braucht einen neuen Lauf">Nicht transkribiert</span>';
  else if (isUnanswered(page)) typeBadge = ' <span class="badge-page-type badge-page-missing">Ohne Antwort</span>';
  else if (page?.type === 'blank') typeBadge = ' <span class="badge-page-type badge-page-blank">Leer</span>';

  // Per-page consensus agreement dot
  let agreementDot = '';
  const compared = obj.consensus && comparedPage(obj.consensus, page, state.currentPage);
  if (wasCompared(compared)) {
    const label = `Modellkonsensus auf dieser Seite: ${AGREEMENT_LABELS[compared.agreement] || compared.agreement}, CER ${percent(pageCer(compared))}`;
    agreementDot = ` <span class="viewer__page-agreement agreement-${escapeHtml(compared.agreement)}" tabindex="0" role="img" aria-label="${escapeHtml(label)}" data-tooltip="${escapeHtml(label)}"></span>`;
  }

  // Colour charts are left out of pages[], so their number comes from the signals.
  const unanswered = pages.filter(isUnanswered).length;
  const blankCount = pages.filter(p => p.type === 'blank').length - unanswered;
  const chartCount = Number(qs?.color_chart_pages) || 0;
  const parts = [
    chartCount > 0 && `${total + chartCount} Scans, davon ${chartCount} mit Farbskala ausgeblendet`,
    blankCount > 0 && `${blankCount} leer`,
    unanswered > 0 && `${unanswered} ohne Antwort`,
  ].filter(Boolean);
  const scanInfo = parts.length ? ` <span class="viewer__scan-info">(${parts.join(', ')})</span>` : '';

  const pageInfoEl = document.getElementById('pageInfo');
  const hadFocus = pageInfoEl.contains(document.activeElement);
  const number = `<span class="viewer__nav-unit">Seite</span> ${total ? state.currentPage + 1 : 0} / ${total}`;
  pageInfoEl.innerHTML = (total > 1
    ? `<button type="button" class="viewer__page-current" data-tooltip="Klicken, um zu einer Seite zu springen">${number}</button>`
    : `<span class="viewer__page-current">${number}</span>`) + typeBadge + agreementDot + anomalyMark + scanInfo;
  if (hadFocus) pageInfoEl.querySelector('button')?.focus();
  document.getElementById('prevPageBtn').disabled = state.currentPage === 0;
  document.getElementById('nextPageBtn').disabled = state.currentPage >= total - 1;

  // Object navigation
  const idx = state.filteredObjects.findIndex(o => o.id === state.currentObjectId);
  document.getElementById('prevObjBtn').disabled = idx <= 0;
  document.getElementById('nextObjBtn').disabled = idx < 0 || idx >= state.filteredObjects.length - 1;
  document.getElementById('objInfo').innerHTML =
    idx >= 0
      ? `<span class="viewer__nav-unit">Objekt</span>${idx + 1} / ${state.filteredObjects.length}`
      : '';
}

function activatePageJumpInput() {
  const obj = getViewerObject(state.currentObjectId);
  if (!obj) return;
  const total = (obj.pages || []).length;
  if (total <= 1) return;

  const el = document.getElementById('pageInfo');
  el.innerHTML = `<span class="viewer__nav-unit">Seite</span><input type="number" class="viewer__page-jump" id="pageJumpInput"
    min="1" max="${total}" value="${state.currentPage + 1}" aria-label="Seite von 1 bis ${total}" />`;

  const input = document.getElementById('pageJumpInput');
  input.focus();
  input.select();

  const ac = new AbortController();
  const restore = () => { ac.abort(); renderViewerNav(); };
  const restoreFocus = () => el.querySelector('button')?.focus();

  input.addEventListener('keydown', e => {
    if (e.key === 'Enter') {
      e.preventDefault();
      ac.abort();
      const val = parseInt(input.value, 10);
      if (val >= 1 && val <= total && val - 1 !== state.currentPage) {
        changeViewerPage(val - 1 - state.currentPage);
      } else {
        renderViewerNav();
      }
      restoreFocus();
    }
    if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); restore(); restoreFocus(); }
  });
  input.addEventListener('blur', restore, { once: true, signal: ac.signal });
}

function renderViewerPage() {
  hideTooltip();
  const obj = getViewerObject(state.currentObjectId);
  if (!obj) return;

  // Bildansicht nur bei einem echten Seiten- oder Objektwechsel zuruecksetzen.
  // renderViewerPage() laeuft auch beim Umschalten Lese-/Edit-Modus und nach
  // jedem Undo — ein Reset an dieser Stelle warf eine eingestellte Drehung weg,
  // sobald man auf "Bearbeiten" klickte. Die Drehung ueberlebt zusaetzlich den
  // Seitenwechsel innerhalb eines Objekts: quer eingescannte Konvolute sind
  // in aller Regel durchgehend quer, Zoom und Pan werden trotzdem neu gesetzt.
  const viewKey = `${state.currentObjectId}:${state.currentPage}`;
  if (imgView.viewKey !== viewKey) {
    const sameObject = imgView.objectKey === state.currentObjectId;
    imgView.viewKey = viewKey;
    imgView.objectKey = state.currentObjectId;
    imgViewReset(!sameObject);
  } else {
    imgViewApply();
  }

  // Image
  const img = document.getElementById('faksimile');
  const spinner = document.getElementById('imgSpinner');
  if (img && spinner) {
    const imgUrl = (obj.images && obj.images[state.currentPage]) || '';
    img.classList.add('is-hidden');
    spinner.textContent = 'Lade Bild…';
    spinner.className = 'viewer__img-spinner';

    // The scans behind /local-image/ are served by pipeline/serve.py only.
    const localOnly = imgUrl.startsWith('/local-image/') && !state.isLocal;
    if (imgUrl && !localOnly) {
      // imgViewApply() erst nach dem Laden erneut: die Fit-Skalierung einer
      // Drehung braucht die tatsaechlichen Wrapper-Masse.
      img.onload = () => { img.classList.remove('is-hidden'); spinner.classList.add('is-hidden'); applyFitMode(); imgViewApply(); syncLayoutOverlayPosition(); };
      img.onerror = () => {
        spinner.textContent = 'Das Faksimile dieser Seite konnte nicht geladen werden. Es fehlt auf dem Bildserver, oder der Server ist nicht erreichbar.';
        spinner.className = 'viewer__img-error';
      };
      img.src = imgUrl;
      img.alt = `${obj.titleClean || obj.label}, Seite ${state.currentPage + 1}`;
    } else {
      // A scan still loading for the previous page must not appear here.
      img.onload = img.onerror = null;
      img.removeAttribute('src');
      spinner.textContent = 'Für diese Seite ist kein öffentliches Faksimile verfügbar.';
      spinner.className = 'viewer__img-error';
    }
  }

  renderPageText(obj);

  // Context bar below panels
  renderViewerContext(obj);

  renderViewerNav();
  updateEditButtons();

  // Update diff if active
  if (state.diffMode) renderDiffView();

  // Layout overlay
  renderLayoutOverlay();
}

function renderPageText(obj) {
  const page = (obj.pages || [])[state.currentPage];
  const edited = state.editedTranscriptions.get(editKey(obj.id, state.currentPage));
  const text = (edited ? edited.transcription : page?.transcription) || '';

  if (state.editMode && state.isLocal) {
    // A late answer of the server must neither replace what is being typed nor
    // move the cursor.
    const open = isOpenInTextarea(obj.id, state.currentPage);
    if (open && hasTypedText()) return;
    if (!open || state.editing.text !== text) renderEditMode(text);
    state.editing = {
      objectId: obj.id,
      page: state.currentPage,
      text,
      base: edited ? edited.base : obj.revision,
    };
  } else {
    renderReadMode(text, isPageEdited(obj, state.currentPage));
  }
  if (isUnanswered(page)) {
    document.querySelector('.viewer__transcription-wrap').insertAdjacentHTML('afterbegin',
      '<p class="viewer__page-notice">Das Modell hat zu diesem Scan keine Antwort gegeben. Die Seite ist als leer ergänzt, auf dem Scan kann trotzdem Text stehen. Der Text der übrigen Seiten kann um Seiten verschoben stehen.</p>');
  }
}

function isOpenInTextarea(objectId, page) {
  return !!document.getElementById('transcriptionEdit')
    && state.editing?.objectId === objectId && state.editing.page === page;
}

function hasTypedText() {
  return document.getElementById('transcriptionEdit').value !== state.editing.text;
}

function renderReadMode(transcription, isEdited) {
  const wrap = document.querySelector('.viewer__transcription-wrap');
  if (!wrap) return;
  const label = isEdited ? '<span class="viewer__modified-label">bearbeitet</span> ' : '';
  wrap.innerHTML = `${label}<div class="viewer__transcription" id="transcription">${renderTranscription(transcription)}</div>`;
}

let keepTimer;

function renderEditMode(transcription) {
  const wrap = document.querySelector('.viewer__transcription-wrap');
  if (!wrap) return;
  wrap.innerHTML = '<textarea class="viewer__transcription-edit" id="transcriptionEdit"></textarea>';
  const textarea = document.getElementById('transcriptionEdit');
  textarea.value = transcription || '';
  textarea.setAttribute('aria-label', `Transkription der Seite ${state.currentPage + 1}`);
  // An approval no longer covers the text once somebody types.
  textarea.addEventListener('input', () => {
    updateEditButtons();
    // Kept in the browser as well, because a crash fires no beforeunload.
    clearTimeout(keepTimer);
    keepTimer = setTimeout(() => { keepTypedText(); updateEditButtons(); }, 800);
  });
}

/* ----- Editorisches Markup (Annotationsprotokoll §3) -----
   Die Marker sind schnell falsch gesetzt: [?] gehoert ohne Leerzeichen ans Wort,
   Streichung und Einfuegung umschliessen eine Auswahl, [Marginalie:] gehoert ans
   Seitenende nach einer Leerzeile. Die Leiste macht genau das — statt dass die
   Regel beim Tippen aus dem Gedaechtnis rekonstruiert werden muss. */
const MARKUP_ACTIONS = {
  strike:      { wrap: ['~~', '~~'], placeholder: 'gestrichener Text' },
  insert:      { wrap: ['{', '}'], placeholder: 'eingefügter Text' },
  quer:        { wrap: ['[quer: ', ']'], placeholder: 'quer geschriebener Text' },
  kopf:        { wrap: ['[kopf: ', ']'], placeholder: 'kopfstehender Text' },
  uncertain:   { append: '[?]' },
  illegible:   { insert: '[...]' },
  'illegible-n': { insert: '[...N...]', select: 'N' },
  marginalie:  { atEnd: '[Marginalie:] ' },
};

function applyMarkup(kind) {
  const ta = document.getElementById('transcriptionEdit');
  const action = MARKUP_ACTIONS[kind];
  if (!ta || !action) return;

  const value = ta.value;
  const start = ta.selectionStart;
  const end = ta.selectionEnd;
  let next = value;
  let selStart;
  let selEnd;

  if (action.wrap) {
    const [open, close] = action.wrap;
    const selected = value.slice(start, end) || action.placeholder;
    next = value.slice(0, start) + open + selected + close + value.slice(end);
    // Ohne Auswahl den Platzhalter markieren, damit direkt drueber getippt wird
    selStart = start + open.length;
    selEnd = selStart + selected.length;
  } else if (action.append) {
    // [?] bezieht sich auf das vorangehende Wort und darf kein Leerzeichen davor
    // haben. Steht der Cursor mitten im Wort, ans Wortende springen — aber nur
    // ueber Wortzeichen, damit der Marker bei "Klard," vor das Komma kommt und
    // nicht dahinter.
    let pos = end;
    while (pos < value.length && /[\p{L}\p{N}\-'’]/u.test(value[pos])) pos++;
    next = value.slice(0, pos) + action.append + value.slice(pos);
    selStart = selEnd = pos + action.append.length;
  } else if (action.atEnd) {
    // Randbemerkung ans Seitenende, nach einer Leerzeile
    const body = value.replace(/\s+$/, '');
    const sep = body ? '\n\n' : '';
    next = body + sep + action.atEnd;
    selStart = selEnd = next.length;
  } else {
    next = value.slice(0, start) + action.insert + value.slice(end);
    if (action.select) {
      const rel = action.insert.indexOf(action.select);
      selStart = start + rel;
      selEnd = selStart + action.select.length;
    } else {
      selStart = selEnd = start + action.insert.length;
    }
  }

  ta.value = next;
  ta.focus();
  ta.setSelectionRange(selStart, selEnd);
  ta.dispatchEvent(new Event('input')); // kept and shown as unsaved like typed text
  // Bewusst kein saveCurrentEdit() — sonst ginge pro Markup-Klick ein Write ins
  // Pipeline-JSON. Wie getippter Text wird die Aenderung bei Ctrl+S, Seiten-
  // wechsel oder Verlassen des Edit-Modus uebernommen.
}

function toggleGuidelines(force) {
  const panel = document.getElementById('guidelinesPanel');
  const btn = document.getElementById('guidelinesBtn');
  if (!panel) return;
  const show = force !== undefined ? force : panel.classList.contains('is-hidden');
  panel.classList.toggle('is-hidden', !show);
  setPressed(btn, show);
  if (show) panel.scrollTop = 0;
}

function hasTranscribedPages(obj) {
  if (!obj) return false;
  if (obj.hasTranscribedPages === false) return false;
  const pages = obj.pages || [];
  if (pages.length === 0) return false;
  if (obj.hasTranscribedPages === true) return true;
  // Fallback for cached data without hasTranscribedPages flag
  return pages.some(p => p.page_position != null || !/^Nicht transkribiert: Modellantwort ohne verwertbare Seiten\./.test(p.notes || ''));
}

/* Takes the text of the textarea over as unsaved text. */
function keepTypedText() {
  const { editing } = state;
  const textarea = document.getElementById('transcriptionEdit');
  if (!state.editMode || !state.isLocal || !textarea || !editing) return;
  if (!hasTypedText() || !hasTranscribedPages(getViewerObject(editing.objectId))) return;
  typedHere.set(editKey(editing.objectId, editing.page), textarea.value);
  setEdit(editKey(editing.objectId, editing.page), { transcription: textarea.value, base: editing.base });
  editing.text = textarea.value;
}

/* Stores the page open in the textarea. Resolves to 'stored', to 'unchanged' if there
   was nothing to store, or to false. */
async function saveCurrentEdit() {
  if (!state.editMode || !state.isLocal || !state.editing) return false;
  keepTypedText();
  const { objectId, page } = state.editing;
  if (!state.editedTranscriptions.has(editKey(objectId, page))) return 'unchanged';
  const reviewerName = ensureReviewer();
  return enqueue(objectId, async () => {
    const edit = state.editedTranscriptions.get(editKey(objectId, page));
    if (!edit) return false; // stored by an earlier task of the queue, or discarded
    if (edit.transcription === getViewerObject(objectId).pages[page].transcription) {
      setEdit(editKey(objectId, page), null); // typed back to the stored text
      showStoredState(objectId);
      return 'unchanged';
    }
    return await sendReview(objectId, [page], reviewerName) && 'stored';
  });
}

function saveAndReport() {
  saveCurrentEdit().then(outcome => {
    if (outcome) showToast(outcome === 'stored' ? 'Gespeichert' : 'Keine Änderung zu speichern');
  });
  updateEditButtons();
}

/* Sends one change to the review server and takes over the state it answers with.
   Runs inside the queue of the object. Returns the answer, or null after telling
   the user what went wrong. unsavedNote says what happens to the texts sent along. */
async function postChange(objectId, endpoint, payload, { unsavedNote = () => '', onConflict } = {}) {
  const catalogObj = state.catalog.find(o => o.id === objectId);
  const detail = getObjectDetail(catalogObj);
  let resp, answer;
  try {
    // Without a limit a request that hangs would block the object for good.
    resp = await fetch(`/api/${endpoint}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        object_id: catalogObj.pid.replace('o:', 'o_'),
        collection: catalogObj.collection,
        ...payload,
      }),
      signal: AbortSignal.timeout(SAVE_TIMEOUT_MS),
    });
    answer = await resp.json();
  } catch {
    // The change may have arrived even though the answer did not.
    const reloaded = await refreshFromResults(catalogObj);
    showStoredState(objectId);
    showToast(reloaded
      ? `Keine Antwort auf das Speichern. Das Objekt ist neu geladen und zeigt, was gespeichert ist. ${unsavedNote()}`
      : `Speichern fehlgeschlagen: Server nicht erreichbar. ${unsavedNote()}`, 12000);
    return null;
  }
  if (answer.conflict) {
    markUnseenChange(detail);
    const reloaded = await refreshFromResults(catalogObj);
    showStoredState(objectId);
    showToast(onConflict(reloaded), 12000);
    return null;
  }
  if (!resp.ok || !answer.ok) {
    showToast(`Speichern fehlgeschlagen: ${answer.error || `HTTP ${resp.status}`} ${unsavedNote()}`, 12000);
    return null;
  }
  // A query names no expected state and changes none that a revision covers. Another
  // revision therefore means a change by someone else, which has to be shown first.
  if (endpoint === 'consult' && answer.revision !== detail.revision) {
    const reloaded = await refreshFromResults(catalogObj);
    showStoredState(objectId);
    return { ...answer, foreignChange: reloaded ? 'ist jetzt neu geladen. Bitte vor einer Freigabe erneut prüfen' : 'ließ sich nicht neu laden. Bitte die Seite neu laden' };
  }
  takeOverState(catalogObj, detail, answer);
  // The server has just confirmed the state on the screen.
  detail.live = !detail.outdatedPages;
  return answer;
}

/* Sends the unsaved texts of the given pages, with a status if it is an
   approval. The texts stay unsaved until the server has stored them. */
async function sendReview(objectId, pageIndices, reviewerName, status) {
  const detail = getObjectDetail(state.catalog.find(o => o.id === objectId));
  const edits = pageIndices.map(i => [i, state.editedTranscriptions.get(editKey(objectId, i))]);
  // The state the texts were typed against. The current one would overwrite
  // what someone else has saved since.
  const expected = edits.length ? edits[0][1].base : detail.revision;
  const payload = { reviewed_by: reviewerName, expected_revision: expected };
  if (status) payload.status = status;
  if (edits.length) {
    payload.pages = edits.map(([i, edit]) => ({
      page: detail.pages[i].page ?? (i + 1),
      page_position: detail.pages[i].page_position,
      transcription: edit.transcription,
    }));
  }
  const stillUnsaved = () => edits.some(([i]) => state.editedTranscriptions.has(editKey(objectId, i)));
  const answer = await postChange(objectId, status ? 'approve' : 'edit', payload, {
    unsavedNote: () => (stillUnsaved() ? whereTextIsKept() : ''),
    onConflict: reloaded => {
      const now = reloaded
        ? 'Das Objekt wurde inzwischen geändert und ist jetzt neu geladen.'
        : 'Das Objekt wurde inzwischen geändert, der neue Stand ließ sich aber nicht laden. Bitte die Seite neu laden.';
      if (!edits.length) return `Nicht freigegeben: ${now} Bitte vor der Freigabe erneut prüfen.`;
      if (!stillUnsaved()) return `Dein Text ist bereits gespeichert. ${now}`;
      return `Konflikt (409): ${now} ${whereTextIsKept()} Um ihn zu übernehmen, kopieren, im Bearbeitungsmodus „Seite zurücksetzen“ wählen und in den aktuellen Text einarbeiten.`;
    },
  });
  if (!answer) return null;

  ownSaves.set(`${objectId}|${expected}`, answer.revision);
  for (const [i, edit] of edits) {
    const page = detail.pages[i];
    if (page.transcription !== edit.transcription) {
      page.original ??= page.transcription;
      page.transcription_llm ??= page.transcription;
    }
    page.transcription = edit.transcription;
    if (page.original === page.transcription) delete page.original;
    // A text typed on during the request is an entry of its own and stays unsaved.
    if (state.editedTranscriptions.get(editKey(objectId, i)) === edit) setEdit(editKey(objectId, i), null);
  }
  moveOwnTextsOn(objectId, expected, answer.revision);
  showStoredState(objectId);
  return answer;
}

/* Own texts typed against the same state move on with the own save. */
function moveOwnTextsOn(objectId, from, to) {
  for (const i of unsavedPages(objectId)) {
    const edit = state.editedTranscriptions.get(editKey(objectId, i));
    if (edit.base === from) setEdit(editKey(objectId, i), { ...edit, base: to });
  }
  if (state.editing?.objectId === objectId && state.editing.base === from) state.editing.base = to;
}

/* The object on the screen after its stored state has changed. */
function showStoredState(objectId) {
  if (state.currentObjectId !== objectId) return;
  const obj = getViewerObject(objectId);
  renderPageText(obj);
  renderViewerContext(obj);
  updateEditButtons();
  if (state.diffMode) renderDiffView(); // opened while the text was still being stored
}

function updateEditButtons() {
  const focused = document.activeElement;
  const editBtn = document.getElementById('editBtn');
  const editSaveBtn = document.getElementById('editSaveBtn');
  const undoPageBtn = document.getElementById('editUndoPageBtn');
  const discardBtn = document.getElementById('discardBtn');
  const indicator = document.getElementById('editIndicator');
  const statusBar = document.getElementById('editStatus');

  const currentObj = state.currentObjectId ? getViewerObject(state.currentObjectId) : null;
  const objCount = (currentObj?.pages || []).filter((_, i) => isPageEdited(currentObj, i)).length;
  const unsavedCount = currentObj ? unsavedPages(currentObj.id).length : 0;
  const hasPageEdit = !!currentObj && isPageEdited(currentObj, state.currentPage);

  // Correcting needs the review server and stays out of the public view.
  editBtn.classList.toggle('is-hidden', !state.isLocal);
  editBtn.disabled = !canEdit(currentObj);
  editBtn.dataset.tooltip = editBlockedReason(currentObj)
    || (state.editMode ? 'Zurück zur Leseansicht. Der Text wird gespeichert' : 'Transkription bearbeiten');

  setPressed(editBtn, state.editMode);
  indicator.classList.toggle('visible', objCount > 0);

  // Show save/undo only in edit mode
  editSaveBtn.classList.toggle('is-hidden', !state.editMode);
  undoPageBtn.classList.toggle('is-hidden', !(state.editMode && hasPageEdit));
  discardBtn.classList.toggle('is-hidden', !(unsavedCount > 0 && state.isLocal));

  // Markup-Leiste nur im Edit-Modus — sie schreibt in die Textarea
  document.getElementById('markupBar')
    ?.classList.toggle('is-hidden', !(state.editMode && state.isLocal));

  // A switched-off button cannot be focused, so the reason also stands in the bar.
  const why = editBlockedReason(currentObj);
  const notice = state.isLocal && currentObj && why ? escapeHtml(why)
    : objCount > 0 ? `<strong>${objCount} ${objCount === 1 ? 'Seite' : 'Seiten'}</strong> an diesem Objekt bearbeitet${unsavedCount ? `, davon ${unsavedCount} nicht gespeichert` : ''}` : '';
  if (statusBar.innerHTML !== notice) statusBar.innerHTML = notice;
  statusBar.classList.toggle('is-hidden', !notice);

  const diffBtn = document.getElementById('diffBtn');
  const consensus = currentObj && consensusSummary(currentObj);
  const corrected = !!currentObj && hasCorrections(currentObj);
  diffBtn.disabled = !consensus && !corrected;
  diffBtn.innerHTML = `&#8700; Vergleich${consensus ? ` <span class="diff-btn__status diff-btn__status--${escapeHtml(consensus.cls)}">CER ${escapeHtml(consensus.cer)}</span>` : ''}`;
  diffBtn.dataset.tooltip = [
    corrected && 'Korrekturen gegenüber dem Text des Modells zeigen.',
    consensus && consensus.tip,
  ].filter(Boolean).join(' ') || 'Kein Vergleich möglich: Das Objekt ist nicht korrigiert und nicht mit einem zweiten Modell verglichen';

  // Approval: the buttons show the stored status and are idle while it covers the text.
  const editable = canEdit(currentObj);
  const unsettled = unsavedCount > 0 || hasOpenTypedText();
  const human = !!currentObj && isHumanChecked(currentObj) && !currentObj.correctedSinceApproval && !unsettled;
  const approveBtn = document.getElementById('approveBtn');
  approveBtn.classList.toggle('is-hidden', !state.isLocal);
  approveBtn.disabled = !editable || human;
  approveBtn.classList.toggle('approved', human);
  approveBtn.innerHTML = human ? '&#10003; Freigegeben' : '&#10003; Approve';
  approveBtn.dataset.tooltip = why || (human
    ? 'Dieser Text ist freigegeben. Nach einer Korrektur ist eine neue Freigabe möglich'
    : 'Objekt freigeben: alle Seiten am Faksimile gegengelesen. Speichert offene Texte mit');

  const gtVerifyBtn = document.getElementById('gtVerifyBtn');
  const groundTruth = human && currentObj.reviewStatus === 'gt_verified';
  gtVerifyBtn.classList.toggle('is-hidden', !state.isLocal);
  gtVerifyBtn.disabled = !editable || groundTruth;
  gtVerifyBtn.classList.toggle('approved', groundTruth);
  gtVerifyBtn.innerHTML = groundTruth ? '&#9733; GT Verified' : '&#9733; GT Verify';
  gtVerifyBtn.dataset.tooltip = why || 'Als Ground Truth bestätigen: jede Seite zeichengenau gegen das Faksimile geprüft. Zählt als Referenz für die Fehlerrate';

  const queryBtn = document.getElementById('queryBtn');
  queryBtn.classList.toggle('is-hidden', !state.isLocal);
  queryBtn.disabled = !editable;

  document.getElementById('withdrawBtn').classList.toggle('is-hidden',
    !(state.isLocal && editable && ['approved', 'gt_verified'].includes(currentObj.reviewStatus)));

  // A button that has just been switched off would drop the keyboard focus.
  if (focused?.matches('.viewer__action-btn') && (focused.disabled || focused.classList.contains('is-hidden'))) {
    document.getElementById('viewerMeta').focus();
  }
}

function hasOpenTypedText() {
  return state.editMode && !!document.getElementById('transcriptionEdit') && !!state.editing && hasTypedText();
}

/* Why the object on the screen cannot be corrected or approved, or ''. */
function editBlockedReason(obj) {
  if (!hasTranscribedPages(obj)) return 'Nicht bearbeitbar: Objekt hat keine transkribierten Seiten';
  if (state.isLocal && obj.outdatedPages) return 'Nicht bearbeitbar: Die Ergebnisdatei hat andere Seiten als der Viewer. Bitte python pipeline/publish.py ausführen und neu laden';
  if (state.isLocal && !obj.live) return 'Nicht bearbeitbar: Der Prüfserver hat den aktuellen Stand nicht geliefert. Bitte die Seite neu laden';
  return '';
}

function canEdit(obj) {
  return state.isLocal && !editBlockedReason(obj);
}

/* ===== Queries to an expert =====
   A passage nobody here can read is marked for someone who knows the hand. The
   query stands beside the review status, because the rest of the object can be
   checked and approved in the meantime. */

/* All queries of the object, with the way to the page and, locally, the answer. */
function renderQueries(obj) {
  const el = document.getElementById('viewerQueries');
  const queries = obj.consult || [];
  el.classList.toggle('is-hidden', !queries.length);
  const day = iso => new Date(iso).toLocaleDateString('de-AT');
  el.innerHTML = queries.length ? `<h2 class="viewer__queries-title">Rückfragen zur Handschrift</h2><ul>${queries.map(q => {
    const i = obj.pages.findIndex(p => p.page_position === q.page_position);
    const where = i < 0 ? '' : `<a href="#${escapeHtml(viewHash(obj.id, i))}">Seite ${i + 1}</a>: `;
    const outcome = q.resolved_at
      ? `<span class="viewer__query-answer">Erledigt am ${escapeHtml(day(q.resolved_at))}: ${escapeHtml(q.answer)}</span>`
      : `<strong>offen</strong> seit ${escapeHtml(day(q.requested_at))}${canEdit(obj)
        ? ` <button type="button" class="viewer__action-btn" data-resolve="${escapeHtml(q.requested_at)}">Erledigen</button>` : ''}`;
    return `<li>${where}${escapeHtml(q.note)} ${outcome}</li>`;
  }).join('')}</ul>` : '';
}

let queryDraft; // one object per opening of the dialog

/* One dialog for both ends of a query. resolve names the query to be settled;
   without it a new one is raised for the page on the screen. */
function openQueryDialog(resolve) {
  const obj = getViewerObject(state.currentObjectId);
  if (!canEdit(obj)) return;
  const query = obj.consult.find(q => q.requested_at === resolve);
  const dialog = document.getElementById('queryDialog');
  document.getElementById('queryTitle').textContent = query ? 'Rückfrage erledigen' : `Rückfrage zu Seite ${state.currentPage + 1}`;
  document.getElementById('queryHint').textContent = query
    ? `Frage: ${query.note}. Trage die Lesung zuerst im Text nach und antworte hier kurz.`
    : 'Beschreibe die Stelle, die jemand mit Kenntnis der Handschrift ansehen soll. Notiz und Antwort werden mit den Ergebnissen veröffentlicht.';
  document.getElementById('queryText').value = '';
  queryDraft = {};
  dialog.dataset.objectId = obj.id;
  dialog.dataset.resolve = resolve || '';
  dialog.dataset.position = obj.pages[state.currentPage].page_position;
  dialog.showModal();
}

async function submitQuery() {
  const dialog = document.getElementById('queryDialog');
  const { objectId, resolve, position } = dialog.dataset;
  const text = document.getElementById('queryText').value.trim();
  if (!text) return;
  const payload = { reviewed_by: ensureReviewer(), ...(resolve ? { resolve, answer: text } : { page_position: Number(position), note: text }) };
  const submit = document.getElementById('querySubmitBtn');
  if (submit.disabled) return;
  submit.disabled = true;
  const draft = queryDraft;
  let answer;
  try {
    answer = await enqueue(objectId, () => postChange(objectId, 'consult', payload));
  } finally { submit.disabled = false; }
  if (!answer) { // the dialog stays open with the text
    if (draft === queryDraft) document.getElementById('queryText').focus();
    return;
  }
  if (draft === queryDraft) dialog.close(); // another query may be open by now
  showStoredState(objectId);
  const done = resolve ? 'Rückfrage erledigt' : 'Rückfrage gespeichert';
  if (answer.foreignChange) {
    showToast(`${done}. Das Objekt wurde inzwischen geändert und ${answer.foreignChange}.`, 12000);
  } else showToast(done);
}

/* ===== Image Viewer (Zoom, Pan, Rotate) ===== */

const imgView = {
  scale: 1,
  rotation: 0,
  panX: 0,
  panY: 0,
  viewKey: null,             // "objectId:page" der zuletzt gerenderten Ansicht
  objectKey: null,           // objectId dazu — Drehung ueberlebt den Seitenwechsel
  isDragging: false,
  dragStartX: 0,
  dragStartY: 0,
  panStartX: 0,
  panStartY: 0,
  MIN_SCALE: 0.5,
  MAX_SCALE: 8,
  ZOOM_STEP: 1.25,
};

function imgViewReset(resetRotation = true) {
  imgView.scale = 1;
  imgView.panX = 0;
  imgView.panY = 0;
  if (resetRotation) imgView.rotation = 0;
  imgViewApply();
}

function imgViewApply() {
  const wrapper = document.getElementById('imgWrapper');
  if (!wrapper) return;
  wrapper.style.transform =
    `translate(${imgView.panX}px, ${imgView.panY}px) scale(${imgView.scale})${imgViewRotationTransform()}`;
}

/**
 * Drehung um die Panel-Mitte statt um den Wrapper-Ursprung.
 *
 * `transform-origin` ist bewusst `0 0` — die Zoom-auf-den-Cursor-Rechnung in
 * imgViewZoom() haengt daran. Eine Drehung um diesen Punkt kippt das Faksimile
 * aber komplett aus dem Panel heraus (bei 90 Grad liegt es vollstaendig links
 * ausserhalb, und das Panel hat overflow:hidden) — der Drehen-Button sah
 * dadurch aus, als wuerde er das Bild loeschen. Deshalb wird die Drehung hier
 * explizit um die Panel-Mitte gelegt und quer liegende Seiten zusaetzlich so
 * skaliert, dass sie ganz sichtbar bleiben.
 *
 * Bei rotation === 0 wird nichts angehaengt: die Zentrier-Translation wuerde
 * sonst den Modus "Breite einpassen" (Wrapper hoeher als Panel, oben
 * ausgerichtet, vertikal scrollbar) veraendern.
 */
function imgViewRotationTransform() {
  const deg = imgView.rotation;
  if (!deg) return '';

  const panel = document.getElementById('imgPanel');
  const wrapper = document.getElementById('imgWrapper');
  if (!panel || !wrapper) return ` rotate(${deg}deg)`;

  const pw = panel.clientWidth;
  const ph = panel.clientHeight;
  const ww = wrapper.offsetWidth;
  const wh = wrapper.offsetHeight;
  if (!pw || !ph || !ww || !wh) return ` rotate(${deg}deg)`;

  // Bounding Box nach der Drehung: bei 90/270 Grad sind Breite und Hoehe getauscht.
  const quarter = deg % 180 !== 0;
  const boxW = quarter ? wh : ww;
  const boxH = quarter ? ww : wh;
  const fit = Math.min(pw / boxW, ph / boxH, 1);

  return ` translate(${pw / 2}px, ${ph / 2}px) rotate(${deg}deg) scale(${fit})`
    + ` translate(${-ww / 2}px, ${-wh / 2}px)`;
}

/* Zooms towards the pointer, or towards the middle for buttons and keys. */
function imgViewZoom(delta, clientX, clientY) {
  const rect = document.getElementById('imgPanel').getBoundingClientRect();
  const cx = clientX === undefined ? rect.width / 2 : clientX - rect.left;
  const cy = clientY === undefined ? rect.height / 2 : clientY - rect.top;

  const oldScale = imgView.scale;
  const factor = delta > 0 ? imgView.ZOOM_STEP : 1 / imgView.ZOOM_STEP;
  imgView.scale = Math.min(imgView.MAX_SCALE, Math.max(imgView.MIN_SCALE, oldScale * factor));
  // 1.25 and 0.8 do not multiply to exactly 1, and scale 1 means "not zoomed".
  if (Math.abs(imgView.scale - 1) < 0.001) imgView.scale = 1;

  const ratio = imgView.scale / oldScale;
  imgView.panX = cx - ratio * (cx - imgView.panX);
  imgView.panY = cy - ratio * (cy - imgView.panY);
  imgViewApply();
}

function imgViewRotate() {
  imgView.rotation = (imgView.rotation + 90) % 360;
  imgViewApply();
}

/* ===== Layout Overlay ===== */

/**
 * Sync SVG overlay position to the actual rendered image bounds.
 * Needed because object-fit:contain letterboxes the image within its CSS box,
 * but the SVG must cover only the visible image area.
 */
function syncLayoutOverlayPosition() {
  const img = document.getElementById('faksimile');
  const svg = document.getElementById('layoutOverlay');
  if (!img || !svg || !img.naturalWidth || !img.naturalHeight) return;

  const imgW = img.clientWidth;
  const imgH = img.clientHeight;
  const natW = img.naturalWidth;
  const natH = img.naturalHeight;

  const imgAspect = natW / natH;
  const boxAspect = imgW / imgH;

  let renderW, renderH, offsetX, offsetY;
  if (imgAspect > boxAspect) {
    // Wider image → letterboxed top/bottom
    renderW = imgW;
    renderH = imgW / imgAspect;
    offsetX = 0;
    offsetY = (imgH - renderH) / 2;
  } else {
    // Taller image → letterboxed left/right
    renderH = imgH;
    renderW = imgH * imgAspect;
    offsetX = (imgW - renderW) / 2;
    offsetY = 0;
  }

  svg.style.left = offsetX + 'px';
  svg.style.top = offsetY + 'px';
  svg.style.width = renderW + 'px';
  svg.style.height = renderH + 'px';
}

const LAYOUT_LABELS = { paragraph: 'Absatz', heading: 'Überschrift', list: 'Liste', table: 'Tabelle', marginalia: 'Marginalie' };

function renderLayoutOverlay() {
  const svg = document.getElementById('layoutOverlay');
  const panel = document.getElementById('imgPanel');
  if (!svg) return;

  const obj = getViewerObject(state.currentObjectId);
  const page = obj?.pages?.[state.currentPage];
  const regions = page?.layout_regions || [];
  const btn = document.getElementById('navLayoutBtn');
  btn.disabled = !regions.length && !state.layoutVisible;
  btn.dataset.tooltip = regions.length ? 'Layout-Regionen (L)' : NO_REGIONS;

  if (!regions.length || !state.layoutVisible) {
    svg.classList.add('is-hidden');
    panel?.querySelector('.viewer__layout-legend')?.remove();
    return;
  }

  svg.classList.remove('is-hidden');
  syncLayoutOverlayPosition();

  let html = '';
  const typesUsed = new Set();
  for (const r of regions) {
    const [x, y, w, h] = r.bbox.map(Number);
    const type = escapeHtml(r.type);
    const order = escapeHtml(r.reading_order);
    const cls = `layout-region--${type}`;
    typesUsed.add(r.type);
    html += `<rect x="${x}" y="${y}" width="${w}" height="${h}" class="${cls}"><title>${escapeHtml(r.label || LAYOUT_LABELS[r.type] || r.type)} (${escapeHtml(LAYOUT_LABELS[r.type] || r.type)}, Nr. ${order})</title></rect>`;
    html += `<text x="${x + 0.5}" y="${y + 2}" class="layout-region-label">${order}</text>`;
  }
  svg.innerHTML = html;

  // Legend
  panel?.querySelector('.viewer__layout-legend')?.remove();
  let legend = '<div class="viewer__layout-legend">';
  for (const t of Object.keys(LAYOUT_LABELS)) {
    if (!typesUsed.has(t)) continue;
    legend += `<span class="viewer__layout-legend-item"><span class="viewer__layout-legend-swatch swatch--${t}"></span>${LAYOUT_LABELS[t]}</span>`;
  }
  legend += '</div>';
  panel?.insertAdjacentHTML('beforeend', legend);
}

const NO_REGIONS = 'Zu dieser Seite gibt es keine Layout-Regionen';

function toggleLayoutOverlay() {
  if (!state.layoutVisible && document.getElementById('navLayoutBtn').disabled) {
    showToast(NO_REGIONS);
    return;
  }
  state.layoutVisible = !state.layoutVisible;
  const btn = document.getElementById('navLayoutBtn');
  btn.classList.toggle('viewer__nav-btn--layout-active', state.layoutVisible);
  btn.setAttribute('aria-pressed', String(state.layoutVisible));
  renderLayoutOverlay();
}

function initImgViewEvents() {
  const panel = document.getElementById('imgPanel');
  if (!panel) return;

  // Scroll-wheel zoom
  panel.addEventListener('wheel', e => {
    e.preventDefault();
    imgViewZoom(e.deltaY < 0 ? 1 : -1, e.clientX, e.clientY);
  }, { passive: false });

  // Drag-to-pan
  panel.addEventListener('mousedown', e => {
    if (e.button !== 0) return;
    imgView.isDragging = true;
    imgView.dragStartX = e.clientX;
    imgView.dragStartY = e.clientY;
    imgView.panStartX = imgView.panX;
    imgView.panStartY = imgView.panY;
    panel.classList.add('dragging');
    e.preventDefault();
  });

  document.addEventListener('mousemove', e => {
    if (!imgView.isDragging) return;
    imgView.panX = imgView.panStartX + (e.clientX - imgView.dragStartX);
    imgView.panY = imgView.panStartY + (e.clientY - imgView.dragStartY);
    imgViewApply();
  });

  document.addEventListener('mouseup', () => {
    if (!imgView.isDragging) return;
    imgView.isDragging = false;
    const panel = document.getElementById('imgPanel');
    if (panel) panel.classList.remove('dragging');
  });

  // Touch pinch-zoom and drag
  let touchDist = 0;
  let touchMid = { x: 0, y: 0 };

  panel.addEventListener('touchstart', e => {
    if (e.touches.length === 2) {
      e.preventDefault();
      const dx = e.touches[0].clientX - e.touches[1].clientX;
      const dy = e.touches[0].clientY - e.touches[1].clientY;
      touchDist = Math.hypot(dx, dy);
      touchMid = {
        x: (e.touches[0].clientX + e.touches[1].clientX) / 2,
        y: (e.touches[0].clientY + e.touches[1].clientY) / 2,
      };
    } else if (e.touches.length === 1 && imgView.scale > 1) {
      imgView.isDragging = true;
      imgView.dragStartX = e.touches[0].clientX;
      imgView.dragStartY = e.touches[0].clientY;
      imgView.panStartX = imgView.panX;
      imgView.panStartY = imgView.panY;
    }
  }, { passive: false });

  panel.addEventListener('touchmove', e => {
    if (e.touches.length === 2) {
      e.preventDefault();
      const dx = e.touches[0].clientX - e.touches[1].clientX;
      const dy = e.touches[0].clientY - e.touches[1].clientY;
      const newDist = Math.hypot(dx, dy);
      if (touchDist > 0) {
        const ratio = newDist / touchDist;
        imgViewZoom(ratio > 1 ? 1 : -1, touchMid.x, touchMid.y);
        touchDist = newDist;
      }
    } else if (e.touches.length === 1 && imgView.isDragging) {
      e.preventDefault(); // the page itself scrolls on small screens
      imgView.panX = imgView.panStartX + (e.touches[0].clientX - imgView.dragStartX);
      imgView.panY = imgView.panStartY + (e.touches[0].clientY - imgView.dragStartY);
      imgViewApply();
    }
  }, { passive: false });

  panel.addEventListener('touchend', () => {
    imgView.isDragging = false;
    touchDist = 0;
  });
}

/* ===== Comparison: second model, or the corrections ===== */

/* Word-level diff (longest common subsequence). A line break is a token of its
   own, so that the columns keep the lines of the page. */
function diffWords(textA, textB) {
  const tokA = (textA || '').match(/\n|\S+/g) || [];
  const tokB = (textB || '').match(/\n|\S+/g) || [];
  const m = tokA.length;
  const n = tokB.length;

  const dp = Array.from({ length: m + 1 }, () => new Uint16Array(n + 1));
  for (let i = 1; i <= m; i++) {
    for (let j = 1; j <= n; j++) {
      dp[i][j] = tokA[i - 1] === tokB[j - 1] ? dp[i - 1][j - 1] + 1 : Math.max(dp[i - 1][j], dp[i][j - 1]);
    }
  }

  const ops = [];
  let i = m, j = n;
  while (i > 0 || j > 0) {
    if (i > 0 && j > 0 && tokA[i - 1] === tokB[j - 1]) {
      ops.push({ type: 'match', word: tokA[i - 1] });
      i--; j--;
    } else if (j > 0 && (i === 0 || dp[i][j - 1] >= dp[i - 1][j])) {
      ops.push({ type: 'insert', word: tokB[--j] });
    } else {
      ops.push({ type: 'delete', word: tokA[--i] });
    }
  }
  return ops.reverse();
}

/* Both texts side by side. sides name heading, colour class and what a marked
   word means. */
function diffColumns(ops, sides, matchLabel) {
  const column = ({ heading, cls, label }, own) => {
    const text = ops.filter(op => op.type === 'match' || op.type === own).map(op => {
      if (op.word === '\n') return '\n';
      return op.type === 'match'
        ? `${escapeHtml(op.word)} `
        : `<span class="diff__word diff__word--${cls}" data-tooltip="${label}">${escapeHtml(op.word)}</span> `;
    }).join('');
    return `<div class="diff__column"><h2 class="diff__column-header">${escapeHtml(heading)}</h2>${text}</div>`;
  };
  const key = (cls, label) => `<span class="diff__legend-item"><span class="diff__legend-swatch diff__legend-swatch--${cls}"></span> ${label}</span>`;
  return `
    <div class="diff__side-by-side">${column(sides[0], 'delete')}${column(sides[1], 'insert')}</div>
    <div class="diff__legend">${key(sides[0].cls, sides[0].label)}${key(sides[1].cls, sides[1].label)}${key('match', matchLabel)}</div>`;
}

function countWords(ops, type) {
  return ops.filter(op => op.type === type && op.word !== '\n').length;
}

/* The smaller of the two values decides about the agreement of a page, because
   another reading order alone is no disagreement (pipeline/verify.py). */
function pageCer(p) {
  return Math.min(p.cer, p.cer_orderless ?? p.cer);
}

function renderDiffView() {
  const obj = getViewerObject(state.currentObjectId);
  const summary = consensusSummary(obj);
  document.querySelectorAll('.diff__tab').forEach(btn => {
    setPressed(btn, btn.dataset.diffTab === state.diffTab);
    btn.disabled = btn.dataset.diffTab === 'edits' ? !hasCorrections(obj) : !summary;
  });
  document.getElementById('panelLabelRight').textContent =
    state.diffTab === 'edits' ? 'Korrekturen' : 'Vergleich zweier Modelle';
  const show = (stats, content) => {
    document.getElementById('diffStats').innerHTML = stats;
    document.getElementById('diffContent').innerHTML = content;
  };
  const page = obj.pages[state.currentPage];
  if (state.diffTab === 'edits') show(...correctionsView(page));
  else show(...consensusView(obj, page, summary));
}

function consensusView(obj, page, summary) {
  if (!summary) return ['', '<p class="placeholder-message">Dieses Objekt ist nicht mit einem zweiten Modell verglichen.</p>'];
  const overall = `<span data-tooltip="${escapeHtml(summary.tip)}" tabindex="0">Objekt: ${escapeHtml(summary.scope)}</span>`;
  const { consensus } = obj;
  const compared = comparedPage(consensus, page, state.currentPage);
  if (!wasCompared(compared)) {
    return [overall, '<p class="placeholder-message">Diese Seite ist nicht verglichen.</p>'];
  }
  const ops = diffWords(compared.transcription_a, compared.transcription_b);
  return [
    `<span>Diese Seite: CER ${percent(pageCer(compared))}</span>
     <span>${countWords(ops, 'match')} Wörter gleich, ${countWords(ops, 'delete')} nur in A, ${countWords(ops, 'insert')} nur in B</span>
     ${overall}`,
    diffColumns(ops, [
      { heading: `A: ${consensus.model_a || 'Modell A'}`, cls: 'only-a', label: 'Nur in A' },
      { heading: `B: ${consensus.model_b || 'Modell B'}`, cls: 'only-b', label: 'Nur in B' },
    ], 'In beiden gleich'),
  ];
}

/* The text of the model before anybody corrected it. Only the first correction
   keeps it in transcription_llm; older files have it in the edit history. */
function machineText(page) {
  return page.transcription_llm ?? page.edit_history?.[0]?.original_transcription;
}

function isPageCorrected(page) {
  const machine = machineText(page);
  return !!page.edit_history?.length || (machine !== undefined && machine !== page.transcription);
}

function hasCorrections(obj) {
  return (obj.pages || []).some(isPageCorrected);
}

function correctionsView(page) {
  if (!isPageCorrected(page)) return ['', '<p class="placeholder-message">Diese Seite ist nicht korrigiert.</p>'];
  const ops = diffWords(machineText(page), page.transcription);
  const by = (page.edit_history || []).map(entry => {
    const who = `${entry.source === 'agent' ? 'Agent' : 'Mensch'}: ${entry.edited_by || 'Name nicht festgehalten'}`;
    return entry.edited_at ? `${who}, ${new Date(entry.edited_at).toLocaleDateString('de-AT')}` : who;
  });
  const source = by.length ? by.join('; ') : 'Seit dem letzten Aufbau der Viewer-Daten geändert';
  const removed = countWords(ops, 'delete');
  const added = countWords(ops, 'insert');
  return [
    `<span>${removed} ${removed === 1 ? 'Wort' : 'Wörter'} entfernt, ${added} hinzugefügt, ${countWords(ops, 'match')} unverändert</span>`,
    `<p class="diff__edit-meta">${escapeHtml(source)}</p>${diffColumns(ops, [
      { heading: 'Text des Modells', cls: 'edit-old', label: 'Entfernt' },
      { heading: 'Aktueller Text', cls: 'edit-new', label: 'Hinzugefügt' },
    ], 'Unverändert')}`,
  ];
}

function toggleDiffMode() {
  if (state.editMode) {
    saveCurrentEdit();
    state.editMode = false;
    renderViewerPage();
  }
  if (state.diffMode) {
    resetDiffMode();
    return;
  }
  state.diffMode = true;
  state.diffTab = consensusSummary(getViewerObject(state.currentObjectId)) ? 'consensus' : 'edits';
  document.getElementById('textPanel').classList.add('is-hidden');
  document.getElementById('diffPanel').classList.remove('is-hidden');
  setPressed(document.getElementById('diffBtn'), true);
  renderDiffView();
}

function switchDiffTab(tab) {
  state.diffTab = tab;
  renderDiffView();
}

/* ===== Approvals ===== */

function gtVerifyObject(objectId) {
  const obj = getViewerObject(objectId);
  const contentPages = obj.pages.filter(p => (p.type || 'content') === 'content').length;
  const open = obj.openConsult ? `\n\nAchtung: ${obj.openConsult} Rückfrage(n) an diesem Objekt sind noch offen.` : '';
  if (!confirm(`GT Verify: ${contentPages} Seiten mit Text als Ground Truth bestätigen?\n\nDas setzt den höchsten Prüfstatus (gt_verified). Nur verwenden, wenn alle Seiten zeichengenau gegen das Faksimile geprüft sind.${open}`)) return;
  approveObject(objectId, 'gt_verified');
}

/* Approval covers the text on the screen, so unsaved texts go along. */
function approveObject(objectId, status) {
  keepTypedText();
  const obj = getViewerObject(objectId);
  if (!confirmUnseenChange(obj)) return;
  const seen = obj.revision;
  const reviewerName = ensureReviewer(true);
  if (!reviewerName) {
    showToast('Nicht freigegeben: Eine Freigabe braucht den Namen der prüfenden Person.', 6000);
    return;
  }
  return enqueue(objectId, async () => {
    const unsaved = unsavedPages(objectId);
    const current = getViewerObject(objectId).revision;
    const outdated = unsaved.filter(i => state.editedTranscriptions.get(editKey(objectId, i)).base !== current);
    if (outdated.length) {
      showToast(`Nicht freigegeben: Auf Seite ${outdated.map(i => i + 1).join(', ')} steht ein Text zu einem älteren Stand des Objekts. ${whereTextIsKept()} Bitte dort zuerst mit dem aktuellen Text abgleichen.`, 12000);
      updateEditButtons();
      return;
    }
    if (seen !== current && afterOwnSaves(objectId, seen) !== current) {
      showToast('Nicht freigegeben: Das Objekt wurde inzwischen geändert und ist jetzt neu geladen. Bitte vor der Freigabe erneut prüfen.', 12000);
      return;
    }
    const answer = await sendReview(objectId, unsaved, reviewerName, status);
    if (!answer) return;
    delete getObjectDetail(state.catalog.find(o => o.id === objectId)).unseenPages;
    showToast(`${status === 'gt_verified' ? 'Objekt als Ground Truth bestätigt' : 'Objekt freigegeben'} \u2713 (${reviewerName})`, 4000);
  });
}

/* Takes back a human approval, for instance after a click on the wrong object. */
function withdrawApproval(objectId) {
  const { review, revision } = getViewerObject(objectId);
  if (!confirm(`Freigabe von ${review.reviewed_by || 'unbekannt'} zurücknehmen?\n\nDer Text bleibt, wie er ist. Das Objekt gilt danach wieder als nicht von einem Menschen geprüft.`)) return;
  return enqueue(objectId, async () => {
    const answer = await postChange(objectId, 'approve', { status: 'withdrawn', expected_revision: revision, reviewed_by: ensureReviewer() }, {
      onConflict: () => 'Nicht zurückgenommen: Das Objekt wurde inzwischen geändert.',
    });
    if (!answer) return;
    ownSaves.set(`${objectId}|${revision}`, answer.revision);
    moveOwnTextsOn(objectId, revision, answer.revision);
    showStoredState(objectId);
    showToast('Freigabe zurückgenommen');
  });
}

/* ===== Help View ===== */

function showHelp() {
  document.body.className = 'view-help';
  document.title = 'SZD-HTR \u2014 Hilfe';
  state.currentObjectId = null;
  state.editMode = false;
  resetDiffMode();
}

/* ===== Stats Page ===== */

const REASON_LABELS = {
  transcription_failed: 'Transkription fehlgeschlagen',
  transcription_partial: 'Transkription unvollständig',
  page_assignment_unclear: 'Zuordnung unklar',
  page_length_anomaly: 'Auffällige Seitenlänge',
  page_image_mismatch: 'Seitenzahl weicht ab',
  language_mismatch: 'Sprache weicht ab',
};
const REASON_KEYS = Object.keys(REASON_LABELS);
/* short forms for the chips in the catalog row (the cell is narrow) */
const REASON_SHORT_LABELS = {
  transcription_failed: 'Kein Text',
  transcription_partial: 'Unvollständig',
  page_assignment_unclear: 'Zuordnung',
  page_length_anomaly: 'Seitenlänge',
  page_image_mismatch: 'Seitenzahl',
  language_mismatch: 'Sprache',
};
const REASON_TOOLTIPS = {
  transcription_failed: 'Die Modellantwort war nicht auswertbar. Das Objekt hat keinen Text und muss neu transkribiert werden',
  transcription_partial: 'Einzelne Scans kamen ohne Transkription zurück (Chunk-Fehler oder abgebrochene Modellantwort). Sie sind nicht leer, sondern ungelesen und müssen neu transkribiert werden',
  page_assignment_unclear: 'Das Modell hat zu einzelnen Scans nichts geantwortet. Die Seiten sind als leer ergänzt, der Text kann um Seiten verschoben stehen',
  page_length_anomaly: 'Einzelne Seiten weichen stark von der mittleren Textlänge des Objekts ab, ein Hinweis auf Abbruch oder übersehenen Text',
  page_image_mismatch: 'Anzahl transkribierter Seiten weicht von der Anzahl Faksimile-Bilder ab',
  language_mismatch: 'Erkannte Sprache weicht von der TEI-Sprachangabe ab',
};

const CHART_FONT = "'Source Sans 3', sans-serif";
const CHART_COLORS = {
  burgundyAlpha: 'rgba(99, 26, 52, 0.7)',
  success: '#2d6a2d',
  warningOrange: '#c47a20',
  agentBlue: '#1e5a8a',
  muted: '#E0D8CC',
  gold: '#C2A360',
};

function showStatsPage() {
  document.body.className = 'view-stats';
  document.title = 'SZD-HTR \u2014 Statistiken';
  state.currentObjectId = null;
  state.editMode = false;
  resetDiffMode();
  renderStatsPage();
}

function computeStatsData() {
  const d = { total: state.catalog.length, needsReview: 0, reasonCounts: {}, byGroup: {}, groupReasonMatrix: {} };
  for (const o of state.catalog) {
    if (o.needsReview) d.needsReview++;
    const g = o.group || '?';
    d.byGroup[g] ??= { count: 0, label: o.groupLabel || g };
    d.byGroup[g].count++;
    d.groupReasonMatrix[g] ??= {};
    for (const r of o.needsReviewReasons || []) {
      d.reasonCounts[r] = (d.reasonCounts[r] || 0) + 1;
      d.groupReasonMatrix[g][r] = (d.groupReasonMatrix[g][r] || 0) + 1;
    }
  }
  return d;
}

/* Links under a chart: the numbers of the chart, reachable by keyboard. */
function statsLinks(elementId, entries) {
  document.getElementById(elementId).innerHTML = entries.map(e =>
    `<li>${e.color ? `<span class="stats-links__swatch" style="background:${e.color}"></span>` : ''}<a href="#${escapeHtml(e.hash)}">${escapeHtml(e.label)}</a> ${e.count.toLocaleString('de')}</li>`).join('');
}

function chartOptions(overrides) {
  const base = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: { display: false },
      tooltip: { backgroundColor: '#2D2D2D', titleFont: { family: CHART_FONT }, bodyFont: { family: CHART_FONT } },
    },
    scales: {
      x: { ticks: { font: { family: CHART_FONT, size: 11 }, color: '#6B6B6B' }, grid: { color: '#EDE8DF' } },
      y: { ticks: { font: { family: CHART_FONT, size: 11 }, color: '#6B6B6B' }, grid: { color: '#EDE8DF' } },
    },
  };
  if (overrides) Object.assign(base, overrides);
  return base;
}

function axisTitle(text) {
  return { display: true, text, font: { family: CHART_FONT, size: 12 } };
}

function donutOptions() {
  return {
    responsive: true,
    maintainAspectRatio: false,
    cutout: '55%',
    plugins: {
      legend: { display: false },
      tooltip: { backgroundColor: '#2D2D2D', titleFont: { family: CHART_FONT }, bodyFont: { family: CHART_FONT } },
    },
  };
}

function renderStatsPage() {
  for (const c of state.statsCharts) c.destroy();
  state.statsCharts = [];

  const grid = document.getElementById('statsGrid');
  if (!grid || state.catalog.length === 0) return;

  const d = computeStatsData();
  const reasonEntries = Object.entries(d.reasonCounts).sort((a, b) => b[1] - a[1]);
  const signalTotal = reasonEntries.reduce((s, e) => s + e[1], 0);

  const subtitle = document.querySelector('.stats-page__subtitle');
  if (subtitle) subtitle.textContent = `Prüfstand und Qualit\u00e4tssignale von ${d.total.toLocaleString('de')} Objekten. Ein Klick auf eine Zahl zeigt genau diese Objekte im Katalog.`;

  // How much of the handwriting group consists of index sheets with few words
  const handwritten = state.catalog.filter(o => o.group === 'A');
  const sheets = handwritten.filter(o => o.classification === 'Registerblätter').length;
  const sheetShare = Math.round(sheets / handwritten.length * 100);

  // Compute chars-per-page per group for Textcharakteristik
  const groupChars = {};
  for (const obj of state.catalog) {
    const g = obj.group ? `${obj.group} \u2013 ${obj.groupLabel}` : 'Unbekannt';
    if (!groupChars[g]) groupChars[g] = { chars: [], pages: 0, objects: 0 };
    groupChars[g].objects++;
    const cpp = obj.verification?.avgCharsPerPage;
    if (cpp > 0) groupChars[g].chars.push(cpp);
    groupChars[g].pages += obj.contentPages || 0;
  }

  const charsPerGroup = medianCharsPerGroup(groupChars);
  const charsText = `Median der Zeichen pro Inhaltsseite. ${charsPerGroup.map(e => `${e.group}: ${e.median}`).join(', ')}`;

  grid.innerHTML = `
    <div class="stats-section">
      <div class="stats-section__header">
        <h2 class="stats-section__title">1. Prüfstand</h2>
        <p class="stats-section__desc">Mensch-geprüft, Agent-geprüft oder ungeprüft. Eigens gezählt werden Freigaben, bei denen nicht festgehalten ist, wer geprüft hat. Die Qualitätssignale sagen, was zuerst zu sichten ist.</p>
        <p class="stats-section__source">Quelle: <code>serve.py</code> (Prüfserver) + <code>quality_signals.py</code> \u2192 <code>catalog.json</code> (reviewStatus, needsReview)</p>
      </div>
      <div class="stats-section__grid">
        <div class="stats-card">
          <h3 class="stats-card__title">Prüfstatus</h3>
          <div class="stats-card__subtitle">Verteilung der Objekte nach Prüfstatus.</div>
          <div class="stats-card__chart-wrap stats-card__chart-wrap--donut"><canvas id="chartReview" aria-hidden="true"></canvas></div>
          <ul class="stats-links" id="reviewLinks"></ul>
        </div>
        <div class="stats-card">
          <h3 class="stats-card__title">Qualitätssignale</h3>
          <div class="stats-card__subtitle">${signalTotal} Signale bei ${d.needsReview} Objekten.</div>
          <div class="stats-card__chart-wrap stats-card__chart-wrap--hbar"><canvas id="chartReasons" aria-hidden="true"></canvas></div>
          <ul class="stats-links" id="reasonLinks"></ul>
        </div>
      </div>
    </div>

    <div class="stats-section">
      <div class="stats-section__header">
        <h2 class="stats-section__title">2. Textcharakteristik</h2>
        <p class="stats-section__desc">Textdichte pro Inhaltsseite nach Dokumenttyp. Registerblätter, ${sheetShare} % der Gruppe Handschrift, enthalten meist nur Stichwörter. Zeitungsausschnitte sind textdicht.</p>
        <p class="stats-section__source">Quelle: <code>quality_signals.py</code> (chars_per_page) \u2192 <code>catalog.json</code> (verification.avgCharsPerPage)</p>
      </div>
      <div class="stats-section__grid">
        <div class="stats-card stats-card--wide">
          <h3 class="stats-card__title">Zeichen pro Inhaltsseite nach Dokumenttyp</h3>
          <div class="stats-card__subtitle">Median der durchschnittlichen Zeichenzahl pro Inhaltsseite.</div>
          <div class="stats-card__chart-wrap stats-card__chart-wrap--hbar"><canvas id="chartCharsPerPage" role="img" aria-label="${escapeHtml(charsText)}"></canvas></div>
        </div>
      </div>
    </div>

    <div class="stats-section">
      <div class="stats-section__header">
        <h2 class="stats-section__title">3. Signalanalyse</h2>
        <p class="stats-section__desc">Bei welchen Dokumenttypen die Qualitätssignale anschlagen.</p>
        <p class="stats-section__source">Quelle: <code>quality_signals.py</code> (needs_review_reasons) \u2192 <code>catalog.json</code> (needsReviewReasons)</p>
      </div>
      <div class="stats-section__grid">
        <div class="stats-card stats-card--wide">
          <h3 class="stats-card__title">Qualit\u00e4tssignale nach Dokumenttyp</h3>
          <div class="stats-card__subtitle">Anteil der Objekte einer Gruppe, bei denen das Signal anschl\u00e4gt.</div>
          <div id="heatmapContainer"></div>
        </div>
      </div>
    </div>
  `;

  renderHeatmap(d);
  renderReviewDonut();
  renderReasonsChart(d);
  renderCharsPerPageChart(charsPerGroup);
}

function renderReviewDonut() {
  const segments = [
    ['human_verified', 'Mensch-geprüft', CHART_COLORS.success],
    ['reviewer_unrecorded', REVIEWER_UNRECORDED_LABEL, CHART_COLORS.gold],
    ['agent_verified', 'Agent-geprüft', CHART_COLORS.agentBlue],
    ['unflagged', 'Ungeprüft, ohne Signal', CHART_COLORS.muted],
    ['priority', 'Ungeprüft, zuerst sichten', CHART_COLORS.warningOrange],
  ].map(([value, label, color]) => ({
    label, color,
    hash: `catalog?review_status=${value}`,
    count: state.catalog.filter(o => reviewStatusPredicate(o, value)).length,
  })).filter(s => s.count > 0);
  statsLinks('reviewLinks', segments);
  if (typeof Chart === 'undefined') return;
  const opts = donutOptions();
  opts.onClick = (_, elems) => { if (elems.length) navigate(segments[elems[0].index].hash); };
  state.statsCharts.push(new Chart(document.getElementById('chartReview'), {
    type: 'doughnut',
    data: { labels: segments.map(s => s.label), datasets: [{ data: segments.map(s => s.count), backgroundColor: segments.map(s => s.color) }] },
    options: opts,
  }));
}

function medianCharsPerGroup(groupChars) {
  return Object.entries(groupChars)
    .filter(([, v]) => v.chars.length > 0)
    .map(([g, v]) => {
      const sorted = v.chars.slice().sort((a, b) => a - b);
      return { group: g, median: Math.round(sorted[Math.floor(sorted.length / 2)]), objects: v.objects, pages: v.pages };
    })
    .sort((a, b) => b.median - a.median);
}

function renderCharsPerPageChart(entries) {
  if (typeof Chart === 'undefined') return;
  const opts = chartOptions({ indexAxis: 'y' });
  opts.scales.x.title = axisTitle('Zeichen pro Inhaltsseite (Median)');
  opts.plugins.tooltip.callbacks = {
    label: item => `${item.raw} Zeichen (${entries[item.dataIndex].objects} Objekte, ${entries[item.dataIndex].pages} Seiten)`,
  };
  state.statsCharts.push(new Chart(document.getElementById('chartCharsPerPage'), {
    type: 'bar',
    data: {
      labels: entries.map(e => e.group),
      datasets: [{ label: 'Zeichen pro Seite', data: entries.map(e => e.median), backgroundColor: CHART_COLORS.burgundyAlpha }],
    },
    options: opts,
  }));
}

function renderReasonsChart(d) {
  const entries = Object.entries(d.reasonCounts).sort((a, b) => b[1] - a[1])
    .map(([r, count]) => ({ label: REASON_LABELS[r] || r, count, hash: `catalog?reason=${encodeURIComponent(r)}` }));
  statsLinks('reasonLinks', entries);
  if (typeof Chart === 'undefined' || !entries.length) return;
  const opts = chartOptions({ indexAxis: 'y' });
  opts.scales.x.title = axisTitle('Anzahl');
  opts.onClick = (_, elems) => { if (elems.length) navigate(entries[elems[0].index].hash); };
  state.statsCharts.push(new Chart(document.getElementById('chartReasons'), {
    type: 'bar',
    data: {
      labels: entries.map(e => e.label),
      datasets: [{ label: 'Objekte', data: entries.map(e => e.count), backgroundColor: CHART_COLORS.burgundyAlpha }],
    },
    options: opts,
  }));
}

function renderHeatmap(d) {
  const container = document.getElementById('heatmapContainer');
  if (!container) return;
  const groups = Object.keys(d.byGroup).sort();
  if (groups.length === 0) { container.innerHTML = ''; return; }

  const headerCells = REASON_KEYS.map(r => `<th scope="col">${REASON_LABELS[r]}</th>`).join('');
  const rows = groups.map(g => {
    const total = d.byGroup[g].count;
    const matrix = d.groupReasonMatrix[g] || {};
    const cells = REASON_KEYS.map(r => {
      const count = matrix[r] || 0;
      if (count === 0) return '<td><span class="stats-heatmap__cell stats-heatmap__cell--zero">\u2014</span></td>';
      const pct = Math.round(count / total * 100);
      const alpha = Math.min(0.45, pct / 100 * 0.9); // light enough for dark text
      return `<td><a href="#catalog?prompt=${encodeURIComponent(g)}&amp;reason=${encodeURIComponent(r)}" class="stats-heatmap__cell" style="background:rgba(99,26,52,${alpha.toFixed(2)})" data-tooltip="${count} von ${total} Objekten. ${escapeHtml(REASON_TOOLTIPS[r] || REASON_LABELS[r])}">${pct || 'unter 1'} %</a></td>`;
    }).join('');
    return `<tr><td><a href="#catalog?prompt=${encodeURIComponent(g)}" class="stats-heatmap__group">${escapeHtml(g)} \u2013 ${escapeHtml(d.byGroup[g].label)} (${total})</a></td>${cells}</tr>`;
  }).join('');

  container.innerHTML = `<div class="stats-heatmap-wrap"><table class="stats-heatmap"><thead><tr><th scope="col">Gruppe</th>${headerCells}</tr></thead><tbody>${rows}</tbody></table></div>`;
}

/* ===== Event Handlers ===== */

function initEvents() {
  // Stats toggle (event delegation — statsToggle is re-created on each renderStats)
  document.getElementById('catalogStats').addEventListener('click', e => {
    if (e.target.closest('#statsToggle')) toggleStatsDetails(!document.querySelector('#statsDetails.open'));
  });

  // Search
  const searchInput = document.getElementById('searchInput');
  searchInput.addEventListener('input', debounce(() => {
    state.searchQuery = searchInput.value.trim();
    state.catalogPage = 0;
    renderCatalog();
  }, SEARCH_DEBOUNCE_MS));

  // Filters
  for (const def of FILTER_DEFS) {
    document.getElementById(def.elementId).addEventListener('change', e => {
      state.filters[def.key] = e.target.value;
      state.catalogPage = 0;
      renderCatalog();
    });
  }

  // Active filter chips: delegate click for remove/reset
  document.getElementById('activeFilters').addEventListener('click', e => {
    const chip = e.target.closest('.catalog__filter-chip');
    if (!chip) return;
    const key = chip.dataset.filter;
    if (key === 'reset-all') {
      state.searchQuery = '';
      for (const def of FILTER_DEFS) state.filters[def.key] = '';
    } else if (key === 'search') {
      state.searchQuery = '';
    } else if (FILTER_DEFS.some(d => d.key === key)) {
      state.filters[key] = '';
    }
    state.catalogPage = 0;
    restoreFilterUI();
    renderCatalog();
  });

  // Sort
  document.querySelectorAll('.catalog__table th[data-sort]').forEach(th => {
    th.addEventListener('click', () => {
      const field = th.dataset.sort;
      if (state.sortField === field) {
        state.sortAsc = !state.sortAsc;
      } else {
        state.sortField = field;
        state.sortAsc = true;
      }
      state.catalogPage = 0;
      renderCatalog();
    });
  });

  // The title is a link; the rest of the row is a larger target for the pointer.
  const catalogBody = document.getElementById('catalogBody');
  catalogBody.addEventListener('click', e => {
    const chip = e.target.closest('.reason-chip');
    if (chip) {
      // filter by this signal instead of opening the object
      e.stopPropagation();
      state.filters.reviewReason = chip.dataset.reason;
      state.catalogPage = 0;
      restoreFilterUI();
      renderCatalog();
      document.querySelector('.catalog__filter-chip[data-filter="reviewReason"]').focus();
      return;
    }
    const row = e.target.closest('tr[data-id]');
    if (row && !e.target.closest('a')) navigate(viewHash(row.dataset.id));
  });

  // Pagination
  document.getElementById('prevPage').addEventListener('click', () => {
    if (state.catalogPage > 0) { state.catalogPage--; renderCatalog(); }
  });
  document.getElementById('nextPage').addEventListener('click', () => {
    state.catalogPage++;
    renderCatalog();
  });

  // Back to catalog
  document.getElementById('backBtn').addEventListener('click', e => {
    e.preventDefault();
    navigate(buildCatalogHash());
  });

  // Viewer: page nav
  document.getElementById('prevPageBtn').addEventListener('click', () => changeViewerPage(-1));
  document.getElementById('nextPageBtn').addEventListener('click', () => changeViewerPage(1));
  document.getElementById('pageInfo').addEventListener('click', e => {
    if (!e.target.closest('[tabindex="0"], input')) activatePageJumpInput();
  });

  // Viewer: object nav
  document.getElementById('prevObjBtn').addEventListener('click', () => changeViewerObject(-1));
  document.getElementById('nextObjBtn').addEventListener('click', () => changeViewerObject(1));

  // Viewer: Editionsrichtlinien + Markup-Leiste
  document.getElementById('guidelinesBtn')?.addEventListener('click', () => toggleGuidelines());
  document.getElementById('guidelinesCloseBtn')?.addEventListener('click', () => toggleGuidelines(false));
  document.getElementById('markupBar')?.addEventListener('click', e => {
    const btn = e.target.closest('[data-markup]');
    if (btn) applyMarkup(btn.dataset.markup);
  });

  // Viewer: image controls (all in nav bar)
  document.getElementById('navZoomInBtn').addEventListener('click', () => imgViewZoom(1));
  document.getElementById('navZoomOutBtn').addEventListener('click', () => imgViewZoom(-1));
  document.getElementById('navRotateBtn').addEventListener('click', imgViewRotate);
  document.getElementById('navResetBtn').addEventListener('click', () => imgViewReset());
  document.getElementById('navFitBtn').addEventListener('click', toggleFitMode);
  document.getElementById('navLayoutBtn').addEventListener('click', toggleLayoutOverlay);
  initImgViewEvents();

  // Viewer: diff
  document.getElementById('diffBtn').addEventListener('click', toggleDiffMode);
  // The CSP (script-src 'self') blocks inline handlers, so the tabs are wired here.
  document.querySelectorAll('.diff__tab').forEach(btn => {
    btn.addEventListener('click', () => switchDiffTab(btn.dataset.diffTab));
  });

  // Viewer: approve object
  document.getElementById('approveBtn').addEventListener('click', () => {
    if (!state.isLocal || !state.currentObjectId) return;
    approveObject(state.currentObjectId, 'approved');
  });

  // Viewer: GT verify (highest tier — character-level verification against facsimile)
  document.getElementById('gtVerifyBtn').addEventListener('click', () => {
    if (!state.isLocal || !state.currentObjectId) return;
    gtVerifyObject(state.currentObjectId);
  });

  document.getElementById('queryBtn').addEventListener('click', () => openQueryDialog());
  document.getElementById('viewerQueries').addEventListener('click', e => {
    const button = e.target.closest('[data-resolve]');
    if (button) openQueryDialog(button.dataset.resolve);
  });
  document.getElementById('queryCancelBtn').addEventListener('click', () => document.getElementById('queryDialog').close());
  // Handled as a key, because Chromium lets a page stop the cancel event only once.
  // On the document, because the focus leaves the dialog with a button that is switched off.
  document.addEventListener('keydown', e => {
    const dialog = document.getElementById('queryDialog');
    if (e.key !== 'Escape' || !dialog.open) return;
    e.preventDefault();
    e.stopPropagation();
    if (!document.getElementById('queryText').value.trim() || confirm('Den eingegebenen Text verwerfen?')) dialog.close();
  }, true);
  document.getElementById('queryForm').addEventListener('submit', e => { e.preventDefault(); submitQuery(); });

  document.getElementById('withdrawBtn').addEventListener('click', () => {
    if (state.isLocal && state.currentObjectId) withdrawApproval(state.currentObjectId);
  });
  // A held key would click again and could also confirm the question that follows.
  for (const id of ['approveBtn', 'gtVerifyBtn', 'withdrawBtn']) {
    document.getElementById(id).addEventListener('keydown', e => { if (e.repeat) e.preventDefault(); });
  }

  // Viewer: edit toggle
  document.getElementById('editBtn').addEventListener('click', () => {
    if (!canEdit(getViewerObject(state.currentObjectId))) return;
    if (state.diffMode) toggleDiffMode();
    if (state.editMode) saveCurrentEdit();
    state.editMode = !state.editMode;
    renderViewerPage();
  });

  // Viewer: explicit save (in edit mode)
  document.getElementById('editSaveBtn').addEventListener('click', () => {
    if (!state.editMode || !state.isLocal) return;
    saveAndReport();
  });

  // Viewer: undo current page
  document.getElementById('editUndoPageBtn').addEventListener('click', () => {
    const { currentObjectId: objectId, currentPage: i } = state;
    if (!objectId) return;
    // Queued, because a save still under way would store its text after the reset.
    enqueue(objectId, () => {
      const { original } = getViewerObject(objectId).pages[i];
      const hadUnsaved = state.editedTranscriptions.has(editKey(objectId, i));
      setEdit(editKey(objectId, i), null);
      if (state.currentObjectId !== objectId || state.currentPage !== i) return;
      state.editing = null;
      showStoredState(objectId);
      // Differs from the stored text and is therefore stored like a typed one.
      const textarea = document.getElementById('transcriptionEdit');
      if (textarea && !hadUnsaved && original !== undefined) textarea.value = original;
      showToast(`Seite ${i + 1} zurückgesetzt`);
    });
  });

  // Viewer: discard all edits for this object
  document.getElementById('discardBtn').addEventListener('click', () => {
    const objectId = state.currentObjectId;
    if (!objectId || !confirm('Alle nicht gespeicherten Texte dieses Objekts verwerfen?')) return;
    enqueue(objectId, () => {
      const unsaved = unsavedPages(objectId);
      for (const i of unsaved) setEdit(editKey(objectId, i), null);
      if (state.currentObjectId !== objectId) return;
      state.editMode = false;
      renderViewerPage();
      showToast(`${unsaved.length} nicht gespeicherte Seite(n) verworfen`);
    });
  });

  // Keyboard
  document.addEventListener('keydown', e => {
    // Ctrl+S / Cmd+S to save in edit mode (works even in textareas)
    if ((e.ctrlKey || e.metaKey) && e.key === 's') {
      e.preventDefault();
      if (state.editMode && state.isLocal) {
        saveAndReport();
      }
      return;
    }

    // Alt+R dreht das Faksimile auch aus dem Textfeld heraus. Im Edit-Modus
    // liegt der Fokus staendig in der Textarea, dort waere das blanke "R" ein
    // getipptes Zeichen und kein Shortcut.
    if (e.altKey && !e.ctrlKey && !e.metaKey && (e.key === 'r' || e.key === 'R')) {
      if (document.body.classList.contains('view-viewer')) {
        e.preventDefault();
        imgViewRotate();
      }
      return;
    }

    // Everything else with a modifier belongs to the browser (reload, page zoom, back).
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (document.querySelector('dialog[open]')) return;

    // Don't capture when typing in inputs
    if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA' || e.target.tagName === 'SELECT') return;

    if (document.body.classList.contains('view-viewer')) {
      if (e.key === 'ArrowLeft') { e.preventDefault(); changeViewerPage(-1); }
      if (e.key === 'ArrowRight') { e.preventDefault(); changeViewerPage(1); }
      if (e.key === '+' || e.key === '=') { e.preventDefault(); imgViewZoom(1); }
      if (e.key === '-') { e.preventDefault(); imgViewZoom(-1); }
      if (e.key === '0') { e.preventDefault(); imgViewReset(); }
      if (e.key === 'r' || e.key === 'R') { e.preventDefault(); imgViewRotate(); }
      if (e.key === 'l' || e.key === 'L') { e.preventDefault(); toggleLayoutOverlay(); }
      if (e.key === 'g' || e.key === 'G') { e.preventDefault(); toggleGuidelines(); }
      if (e.key === 'Escape') {
        const guidelinesOpen =
          !document.getElementById('guidelinesPanel')?.classList.contains('is-hidden');
        if (guidelinesOpen) {
          toggleGuidelines(false);
        } else if (state.editMode) {
          saveCurrentEdit();
          state.editMode = false;
          renderViewerPage();
        } else {
          navigate(buildCatalogHash());
        }
      }
    }

    // Escape from about/help views
    if (document.body.classList.contains('view-about') && e.key === 'Escape') {
      navigate(buildCatalogHash());
    }
    if (document.body.classList.contains('view-help') && e.key === 'Escape') {
      navigate(buildCatalogHash());
    }
  });

  // Swiping sideways turns the page. A zoomed scan is moved instead, a pinch and
  // a slanted scroll are no swipe.
  let swipe = null;
  document.addEventListener('touchstart', e => {
    const usable = e.touches.length === 1 && document.body.classList.contains('view-viewer')
      && !e.target.closest('textarea, input, dialog') && !(imgView.scale > 1 && e.target.closest('#imgPanel'));
    swipe = usable ? { x: e.touches[0].clientX, y: e.touches[0].clientY } : null;
  }, { passive: true });
  document.addEventListener('touchend', e => {
    if (!swipe) return;
    const dx = e.changedTouches[0].clientX - swipe.x;
    const dy = e.changedTouches[0].clientY - swipe.y;
    swipe = null;
    if (Math.abs(dx) > 60 && Math.abs(dx) > 2 * Math.abs(dy)) changeViewerPage(dx < 0 ? 1 : -1);
  });

  document.querySelector('.skip-link').addEventListener('click', e => {
    e.preventDefault(); // the address holds the view
    [...document.querySelectorAll('main')].find(main => main.offsetParent).focus();
  });
  initTooltips();

  // Hash change
  window.addEventListener('hashchange', route);
  window.addEventListener('storage', dropSettledEdits);

  // Reloading or closing: typed text is kept in the browser, or the browser asks.
  window.addEventListener('beforeunload', e => {
    keepTypedText();
    if (notKept.size) e.preventDefault();
  });

}

function changeViewerPage(delta) {
  if (state.editMode) saveCurrentEdit();
  const obj = getViewerObject(state.currentObjectId);
  if (!obj) return;
  const next = state.currentPage + delta;
  if (next >= 0 && next < (obj.pages || []).length) {
    state.currentPage = next;
    // Update hash without full re-render
    history.replaceState(null, '', '#' + viewHash(state.currentObjectId, state.currentPage));
    renderViewerPage();
    document.getElementById('imgPanel')?.scrollTo(0, 0);
    document.querySelector('.viewer__transcription-wrap')?.scrollTo(0, 0);
  }
}

function changeViewerObject(delta) {
  if (state.editMode) saveCurrentEdit();
  const idx = state.filteredObjects.findIndex(o => o.id === state.currentObjectId);
  const next = idx + delta;
  if (next >= 0 && next < state.filteredObjects.length) {
    navigate(viewHash(state.filteredObjects[next].id));
  }
}

/* ===== Init ===== */

async function init() {
  await detectLocal();
  loadFitMode();
  applyFitMode();

  try {
    await loadCatalog();
    loadEditsFromStorage();
    await refreshCatalogStates();
  } catch {
    document.getElementById('catalog').innerHTML =
      '<div class="loading" style="animation:none">Fehler beim Laden des Katalogs.</div>';
    return;
  }

  state.hasReviewData = state.catalog.some(o => o.needsReview !== undefined);
  initReviewer();
  renderStats();
  // An object reloaded or opened again belongs to the list it was opened from.
  try { parseCatalogParams(sessionStorage.getItem(SS_CATALOG_KEY) || ''); } catch { /* ignore */ }
  updateFilterOptions();
  applyFilters();
  initEvents();
  history.scrollRestoration = 'manual'; // the list is rendered after the browser would scroll
  const typed = document.getElementById('searchInput').value.trim(); // while loading
  route();
  if (typed && !state.searchQuery) {
    state.searchQuery = typed;
    restoreFilterUI();
    renderCatalog();
  }
  applyWorkspacePanel();
  initWorkspaceActions();
}

init();
