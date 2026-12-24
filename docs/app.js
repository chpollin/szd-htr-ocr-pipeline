/* SZD-HTR Viewer — Katalog + Viewer + Edit */
'use strict';

/* ===== Constants ===== */

const ITEMS_PER_PAGE = 50;
const GAMS_BASE = 'https://gams.uni-graz.at/';
const SEARCH_DEBOUNCE_MS = 150;
const MACHINE_ICON = '';
const HUMAN_ICON = '';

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
  {
    key: 'confidence', param: 'confidence', elementId: 'filterConfidence',
    chipLabel: v => v,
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

function isHumanChecked(o) {
  if (isReviewerUnrecorded(o)) return false;
  return !!o.gtVerified || o.reviewStatus === 'gt_verified' || o.reviewStatus === 'approved' || isObjectApproved(o.id);
}

function isUnchecked(o) {
  return !isHumanChecked(o) && !isAgentChecked(o) && !isReviewerUnrecorded(o);
}

/* The server drops the note on approval under a named reviewer; mirror that in
   the loaded data so the badge changes without a rebuild. */
function clearReviewerUnrecorded(objectId, obj, reviewerName) {
  if (!reviewerName) return;
  if (obj?.review) delete obj.review.reviewer_recorded;
  const catalogObj = state.catalog.find(o => o.id === objectId);
  if (catalogObj) delete catalogObj.reviewerRecorded;
}

function isAgentChecked(o) {
  return !isHumanChecked(o) && o.reviewStatus === 'agent_verified';
}

function reviewStatusPredicate(o, v) {
  if (v === 'human_verified') return isHumanChecked(o);
  if (v === 'agent_verified') return isAgentChecked(o);
  if (v === 'reviewer_unrecorded') return isReviewerUnrecorded(o);
  if (v === 'unchecked') return isUnchecked(o);
  if (v === 'priority') return isUnchecked(o) && !!o.needsReview;
  return true;
}



const LS_KEY = 'szd-htr-edits';
const LS_GT_KEY = 'szd-htr-gt-reviews';
const LS_FIT_KEY = 'szd-htr-fit-mode';
const LS_APPROVE_KEY = 'szd-htr-approvals';
const LS_REVIEWER_KEY = 'szd-htr-reviewer';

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

// Modellkonsensus = automatischer Cross-Model-Vergleich (2 VLMs transkribieren unabhaengig, Uebereinstimmung wird gemessen)
const CONSENSUS_SHORT = { consensus_verified: 'Verifiz.', consensus_moderate: 'Moderat', consensus_review: 'Abweichung', consensus_divergent: 'Divergent' };
const CONSENSUS_LABELS = { consensus_verified: 'Verifiziert', consensus_moderate: 'Moderat', consensus_review: 'Abweichung', consensus_divergent: 'Divergent' };
const CONSENSUS_TOOLTIPS = {
  consensus_verified: 'Beide VLMs lesen praktisch denselben Text (CER < 3%)',
  consensus_moderate: 'Beide VLMs lesen \u00e4hnlichen Text mit kleinen Abweichungen (CER < 10%)',
  consensus_review: 'Die beiden VLMs weichen st\u00e4rker voneinander ab (CER \u2265 10%)',
  consensus_divergent: 'Die beiden VLMs lesen fundamental verschiedenen Text'
};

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
  filters: { collection: '', ingest: '', unit: '', group: '', confidence: '', reviewStatus: '', reviewReason: '' },
  catalogMeta: {},
  editMode: false,
  diffMode: false,
  diffTab: 'consensus',
  gtReviewMode: false,
  hasReviewData: false,
  hasConsensusData: false,
  editedTranscriptions: new Map(), // editKey → { transcription, base }, only while not stored in results/
  editing: null,             // { objectId, page, text, base } as the textarea was opened
  gtReviews: new Map(),       // objectId:page → { transcription, approved, source }
  gtData: null,               // loaded from groundtruth.json
  aboutHtml: null,             // loaded from about.json
  isLocal: false,
  fitMode: 'height',         // 'height' or 'width'
  layoutVisible: false,      // layout region overlay on/off
  approvals: new Map(),      // objectId → { approved, reviewed_by, reviewed_at }
  reviewer: '',              // Name, unter dem Reviews gespeichert werden
  reviewerAsked: false,      // Nachfrage schon abgelehnt? (nicht erneut nerven)
  statsCharts: [],           // Chart.js instances for stats page (destroyed on re-render)
};

/* ===== Utilities ===== */

function escapeHtml(text) {
  if (!text) return '';
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#x27;');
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
    return `${note[1]}<span class="tm tm-note" title="${kind}">${note[3]}</span>`;
  }

  // Gedrehter Text (Protokoll §3.7): [quer: X] = 90°, [kopf: X] = 180°.
  // Der Text wird nicht wirklich gedreht dargestellt — das waere im Fliesstext
  // unlesbar. Ein Symbol plus Tooltip genuegt, um den Befund sichtbar zu machen.
  const rot = line.match(/^(\s*)\[(quer|kopf):\s?(.+?)\]\s*$/i);
  if (rot) {
    const quer = rot[2].toLowerCase() === 'quer';
    const sym = quer ? '↻' : '⇅';
    const label = quer ? 'quer geschrieben (90°)' : 'kopfstehend (180°)';
    return `${rot[1]}<span class="tm tm-rot" title="${label}"><span class="tm-rot__sym">${sym}</span>${rot[3]}</span>`;
  }

  let s = line;

  // WORT[?] — unsichere Lesung (50-90% sicher). Markiert das Wort, nicht die
  // nachfolgende Interpunktion.
  s = s.replace(/([^\s[\]{}~]+)\[\?\]/g, (full, tok) => {
    let core = tok;
    while (core && MARKUP_TRAIL.includes(core[core.length - 1])) core = core.slice(0, -1);
    if (!core) return full;
    return `<span class="tm tm-unclear" title="unsichere Lesung">${core}</span>${tok.slice(core.length)}`;
  });

  // [...N...] / [...] — unleserliche Passage, Klammer bleibt sichtbar
  s = s.replace(/\[\.{3}(\d+)\.{3}\]/g,
    (_, n) => `<span class="tm tm-gap" title="unleserlich, ca. ${n} Zeichen">[…${n}…]</span>`);
  s = s.replace(/\[\.{3}\]/g, '<span class="tm tm-gap" title="unleserlich">[…]</span>');

  // ~~x~~ — Tilgung, nur bei ausbalancierten Markern
  if ((s.match(/~~/g) || []).length % 2 === 0) {
    s = s.replace(/~~([^~[\]{}]+?)~~/g, '<del class="tm tm-del" title="gestrichen">$1</del>');
  }

  // {x} — Einfuegung, nur wo marker_enrich.py sie auch als <add> exportieren wuerde
  s = s.replace(/\{([^{}~[\]]+)\}/g, (full, payload, offset) => {
    if (!markupIsRealInsertion(s, payload, offset, full.length)) {
      return `<span class="tm tm-brace" title="Geschweifte Klammer — wird nicht als Einfügung exportiert">${full}</span>`;
    }
    return `<ins class="tm tm-add" title="Einfügung (über der Zeile oder am Rand)">${payload}</ins>`;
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
  el.textContent = message;
  el.classList.add('visible');
  clearTimeout(el._timer);
  el._timer = setTimeout(() => el.classList.remove('visible'), durationMs);
}

/* ===== Local Detection ===== */

function detectLocal() {
  const h = location.hostname;
  state.isLocal = h === 'localhost' || h === '127.0.0.1' || h === '' || location.protocol === 'file:';
}

/* ===== Reviewer-Identitaet =====
   Jeder Review wird namentlich zugeschrieben (review.reviewed_by im Ergebnis-
   JSON). Kein Name ist im Code fest verdrahtet — der Checkout liegt auf
   mehreren Rechnern, und eine falsche Zuschreibung entwertet die Aussage von
   "approved"/"gt_verified".

   Quelle in dieser Reihenfolge:
     1. localStorage (in diesem Browser gesetzt, per Klick aenderbar)
     2. Vorschlag des lokalen Servers aus git config user.name (/api/status)
     3. Nachfrage beim ersten Schreibzugriff
   Bleibt alles leer, faellt der Server auf seinen eigenen Default zurueck —
   nie auf einen fremden Personennamen. */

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

async function initReviewer() {
  try { state.reviewer = localStorage.getItem(LS_REVIEWER_KEY) || ''; } catch { state.reviewer = ''; }
  if (state.isLocal && !state.reviewer) {
    try {
      const resp = await fetch('/api/status');
      const data = await resp.json();
      if (data && data.reviewer && data.reviewer !== 'Unbekannt') setReviewer(data.reviewer);
    } catch { /* Server nicht erreichbar — dann fragen wir beim ersten Schreiben */ }
  }
  renderReviewerChip();
}

/** Name fuer einen Schreibzugriff; fragt einmalig nach, wenn noch keiner gesetzt ist. */
function ensureReviewer() {
  if (state.reviewer) return state.reviewer;
  if (state.reviewerAsked) return '';
  state.reviewerAsked = true;
  const input = prompt(
    'Unter welchem Namen sollen deine Reviews gespeichert werden?\n\n' +
    'Der Name steht in jedem bearbeiteten Objekt und laesst sich spaeter nicht automatisch korrigieren.',
    ''
  );
  if (input === null) return '';
  return setReviewer(input);
}

function promptReviewerChange() {
  const input = prompt('Reviewer-Name fuer diesen Browser:', state.reviewer || '');
  if (input === null) return;
  const clean = setReviewer(input);
  state.reviewerAsked = false;
  showToast(clean ? `Reviews werden als "${clean}" gespeichert` : 'Reviewer-Name geloescht');
}

function renderReviewerChip() {
  const el = document.getElementById('workspaceReviewer');
  if (!el) return;
  const name = state.reviewer;
  el.textContent = name ? `Reviewer: ${name}` : 'Reviewer festlegen →';
  el.classList.toggle('is-unset', !name);
  el.title = name
    ? `Reviews werden als "${name}" gespeichert. Klicken zum Aendern.`
    : 'Noch kein Reviewer-Name gesetzt. Klicken zum Festlegen.';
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
  uncommitted: null,   // integer or null if unknown
  lastCommit: null,    // { iso, sha, author } or null
};

function relativeTime(iso) {
  const t = new Date(iso).getTime();
  if (!t) return '';
  const diff = (Date.now() - t) / 1000;
  if (diff < 60) return 'just now';
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  if (diff < 604800) return `${Math.floor(diff / 86400)}d ago`;
  return new Date(iso).toISOString().slice(0, 10);
}

async function fetchRecentCommits() {
  const listEl = document.getElementById('workspaceActivity');
  if (!listEl) return;
  listEl.innerHTML = '<li class="workspace__activity-loading">Loading recent commits\u2026</li>';
  try {
    const resp = await fetch(GITHUB_COMMITS_URL, { headers: { 'Accept': 'application/vnd.github+json' } });
    if (resp.status === 403) {
      listEl.innerHTML = '<li class="workspace__activity-empty">GitHub API rate limit reached \u2014 try again later.</li>';
      return;
    }
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    const commits = await resp.json();
    if (!Array.isArray(commits) || commits.length === 0) {
      listEl.innerHTML = '<li class="workspace__activity-empty">No commits touching results/ yet.</li>';
      return;
    }
    // Cache the most recent commit for summary-line + banner-chip reuse.
    const first = commits[0];
    workspaceStatus.lastCommit = {
      iso: first.commit?.author?.date || '',
      sha: (first.sha || '').slice(0, 7),
      author: first.commit?.author?.name || 'unknown',
    };
    listEl.innerHTML = commits.map(c => {
      const msg = ((c.commit && c.commit.message) || '').split('\n')[0];
      const author = (c.commit && c.commit.author && c.commit.author.name) || 'unknown';
      const when = (c.commit && c.commit.author && c.commit.author.date) || '';
      const sha = (c.sha || '').slice(0, 7);
      const url = c.html_url || '#';
      return `<li class="workspace__commit">
        <a href="${escapeHtml(url)}" target="_blank" rel="noopener" class="workspace__commit-link">
          <span class="workspace__commit-when">${escapeHtml(relativeTime(when))}</span>
          <span class="workspace__commit-msg">${escapeHtml(msg)}</span>
          <span class="workspace__commit-meta">${escapeHtml(author)} \u00b7 <code>${escapeHtml(sha)}</code></span>
        </a>
      </li>`;
    }).join('');
    updateWorkspaceSummary();
  } catch (err) {
    listEl.innerHTML = `<li class="workspace__activity-empty">Could not reach GitHub API (${escapeHtml(err.message || 'offline')}).</li>`;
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
    const n = data.modified || 0;
    workspaceStatus.uncommitted = n;
    const cls = n > 0 ? 'workspace__uncommitted--dirty' : 'workspace__uncommitted--clean';
    const files = (data.files || []).slice(0, 3).map(f => `<code>${escapeHtml(f)}</code>`).join(' ');
    const extra = data.truncated ? ` <span class="workspace__uncommitted-more">+ more</span>` : '';
    el.className = `workspace__uncommitted ${cls}`;
    if (n === 0) {
      el.innerHTML = `<div class="workspace__uncommitted-big">0</div>
        <div class="workspace__uncommitted-note">Working tree clean under <code>results/</code>.</div>`;
    } else {
      el.innerHTML = `<div class="workspace__uncommitted-big">${n}</div>
        <div class="workspace__uncommitted-note">file${n === 1 ? '' : 's'} modified under <code>results/</code>${extra}</div>
        <div class="workspace__uncommitted-files">${files}</div>`;
    }
    updateWorkspaceSummary();
  } catch (err) {
    el.innerHTML = `<div class="workspace__uncommitted-big">\u2014</div>
      <div class="workspace__uncommitted-note">Git status unavailable.</div>`;
    workspaceStatus.uncommitted = null;
    updateWorkspaceSummary();
  }
}

/* ===== Summary line (collapsed state) ===== */

function updateWorkspaceSummary() {
  const sumU = document.getElementById('workspaceSummaryUncommitted');
  const sumA = document.getElementById('workspaceSummaryActivity');
  if (sumU) {
    if (workspaceStatus.uncommitted === null) {
      sumU.textContent = 'status unavailable';
      sumU.className = 'workspace__summary-uncommitted';
    } else if (workspaceStatus.uncommitted === 0) {
      sumU.textContent = 'working tree clean';
      sumU.className = 'workspace__summary-uncommitted workspace__summary-uncommitted--clean';
    } else {
      const n = workspaceStatus.uncommitted;
      sumU.textContent = `${n} uncommitted`;
      sumU.className = 'workspace__summary-uncommitted workspace__summary-uncommitted--dirty';
    }
  }
  if (sumA) {
    if (workspaceStatus.lastCommit && workspaceStatus.lastCommit.iso) {
      const when = relativeTime(workspaceStatus.lastCommit.iso);
      sumA.textContent = `last commit ${when}`;
    } else {
      sumA.textContent = 'last commit —';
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
        showToast('Command copied to clipboard');
      } catch {
        showToast('Copy failed \u2014 select command manually');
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

function readStoredEdits() {
  try {
    // Older versions kept stored texts as well, marked as saved.
    return JSON.parse(localStorage.getItem(LS_KEY) || '[]').filter(([, edit]) => !edit.saved);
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

/* Keys of unsaved texts that a full or blocked storage did not take. */
const notKept = new Set();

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
}

async function loadCollectionData(collection) {
  if (state.collectionData[collection]) return state.collectionData[collection];
  const resp = await fetch(`data/${collection}.json`);
  if (!resp.ok) throw new Error(`Sammlung '${collection}' nicht gefunden`);
  const data = await resp.json();
  state.collectionData[collection] = data;
  return data;
}

/* The built files are as old as their last build. With the review server present,
   take over text and review state from results/ when an object is opened. */
async function refreshFromResults(catalogObj) {
  const detail = getObjectDetail(catalogObj);
  if (!state.isLocal || !detail) return;
  const query = new URLSearchParams({
    object_id: catalogObj.pid.replace('o:', 'o_'), collection: catalogObj.collection,
  });
  let current;
  try {
    // The viewer is blocked while it waits.
    const resp = await fetch(`/api/object?${query}`, { cache: 'no-store', signal: AbortSignal.timeout(10000) });
    if (!resp.ok) return;
    current = await resp.json();
  } catch {
    return; // local without the review server: the built data stay
  }
  // Seen in this window before, and changed since by someone else.
  if (detail.seen && (detail.review?.reviewed_at ?? null) !== (current.review?.reviewed_at ?? null)) markUnseenChange(detail);
  detail.seen = true;
  detail.review = current.review;
  catalogObj.reviewStatus = current.review?.status ?? null;
  if (current.review?.reviewer_recorded === false) catalogObj.reviewerRecorded = false;
  else delete catalogObj.reviewerRecorded;
  detail.pages.forEach((page, i) => {
    const stored = current.pages[page.page_position - 1];
    if (!stored) return;
    if (page.transcription !== stored.transcription) {
      delete page.original;
      detail.unseenPages?.add(i + 1);
    }
    page.transcription = stored.transcription;
    page.notes = stored.notes;
    const key = editKey(catalogObj.id, i);
    if (state.editedTranscriptions.get(key)?.transcription === stored.transcription) setEdit(key, null);
  });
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

/* Review state before an own save → state after it. A click counts for the state
   on the screen at that moment; only own saves may carry it further. */
const ownSaves = new Map();

function afterOwnSaves(objectId, reviewedAt) {
  let current = reviewedAt;
  while (ownSaves.has(`${objectId}|${current}`)) current = ownSaves.get(`${objectId}|${current}`);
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
    return { view: 'catalog', objectId: null, page: 0 };
  }
  // Former bookmarks of the knowledge view; the documents are linked from the project page
  if (/^knowledge(\/|$)/.test(hash)) return { view: 'about' };
  if (hash === 'stats') return { view: 'stats' };
  if (hash === 'about') return { view: 'about' };
  const m = hash.match(/^view\/(.+?)(?:\/(\d+))?$/);
  if (m) return { view: 'viewer', objectId: m[1], page: m[2] ? parseInt(m[2], 10) - 1 : 0 };
  return { view: 'catalog', objectId: null, page: 0 };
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

function parseCatalogParams(hash) {
  const qIdx = hash.indexOf('?');
  if (qIdx === -1) return;
  const params = new URLSearchParams(hash.slice(qIdx + 1));
  for (const def of FILTER_DEFS) {
    if (params.has(def.param)) state.filters[def.key] = params.get(def.param);
  }
  // legacy URL params
  if (params.get('review') === '1') state.filters.reviewStatus = 'priority';
  if (params.has('konvolut')) state.filters.unit = params.get('konvolut');
  const legacyReview = { gt_verified: 'human_verified', llm_ok: 'unchecked', needs_review: 'priority' };
  if (legacyReview[state.filters.reviewStatus]) state.filters.reviewStatus = legacyReview[state.filters.reviewStatus];
  if (params.has('q')) state.searchQuery = params.get('q');
  if (params.has('sort')) state.sortField = params.get('sort');
  if (params.has('asc')) state.sortAsc = params.get('asc') !== '0';
  if (params.has('page')) state.catalogPage = Math.max(0, parseInt(params.get('page'), 10) - 1);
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
}

function route() {
  saveCurrentEdit(); // the address can change while a text is being typed
  const r = parseHash();
  if (r.view === 'viewer' && r.objectId) {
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
  }
}

function resetDiffMode() {
  if (!state.diffMode) return;
  state.diffMode = false;
  state.diffTab = 'consensus';
  const diffPanel = document.getElementById('diffPanel');
  const textPanel = document.getElementById('textPanel');
  const labelRight = document.getElementById('panelLabelRight');
  const diffBtn = document.getElementById('diffBtn');
  if (diffPanel) diffPanel.classList.add('is-hidden');
  if (textPanel) textPanel.classList.remove('is-hidden');
  if (labelRight) labelRight.textContent = 'Transkription';
  if (diffBtn) diffBtn.classList.remove('active');
  // Reset tab visuals
  document.querySelectorAll('.diff__tab').forEach(btn => {
    btn.classList.toggle('active', btn.dataset.diffTab === 'consensus');
  });
  // The headers follow the tab, otherwise a reopened diff shows the edits header over consensus content.
  document.getElementById('diffHeaderConsensus').classList.remove('is-hidden');
  document.getElementById('diffHeaderEdits').classList.add('is-hidden');
}

function showCatalog() {
  document.body.className = 'view-catalog';
  document.title = 'SZD-HTR — Katalog';
  state.currentObjectId = null;
  state.editMode = false;
  resetDiffMode();
  requestAnimationFrame(() => document.getElementById('searchInput')?.focus());
}

async function showViewer(objectId, page) {
  document.body.className = 'view-viewer';
  state.currentObjectId = objectId;
  state.currentPage = page || 0;
  state.editMode = false;
  resetDiffMode();

  const viewer = document.getElementById('viewer');
  const catalogObj = state.catalog.find(o => o.id === objectId);
  // Until the object is loaded the previous one is on the screen, while the
  // buttons and the address already mean the new one.
  viewer.inert = state.isLocal && !!catalogObj;
  if (!catalogObj) {
    // The class hides the parts of the previous object. The panels stay in the
    // document, because the next object is rendered into them.
    document.body.classList.add('view-viewer--unknown');
    document.title = 'SZD-HTR — Objekt nicht gefunden';
    document.getElementById('viewerMeta').innerHTML =
      '<p>Objekt nicht gefunden. Unter dieser Adresse steht kein Objekt im <a class="viewer__meta-link" href="#catalog">Katalog</a>.</p>';
    return;
  }

  try {
    await openObject(catalogObj);
  } finally {
    // Another object may be loading by now.
    if (state.currentObjectId === objectId) viewer.inert = false;
  }
}

async function openObject(catalogObj) {
  const objectId = catalogObj.id;
  document.title = `SZD-HTR — ${catalogObj.titleClean || catalogObj.label}`;

  // Load collection data if needed
  if (!state.collectionData[catalogObj.collection]) {
    document.getElementById('viewerPanels').classList.add('loading-data');
    try {
      await loadCollectionData(catalogObj.collection);
    } catch {
      document.getElementById('viewerPanels').classList.remove('loading-data');
      renderReadMode('Fehler beim Laden der Daten.', null, false);
      return;
    }
    document.getElementById('viewerPanels').classList.remove('loading-data');
  }

  await enqueue(objectId, () => refreshFromResults(catalogObj));
  if (state.currentObjectId !== objectId) return;

  // Skip blank/color_chart pages at start — jump to first content page
  if (state.currentPage === 0) {
    const viewObj = getViewerObject(objectId);
    if (viewObj && viewObj.pages) {
      const firstContentIdx = viewObj.pages.findIndex(p => !p.type || p.type === 'content');
      if (firstContentIdx > 0) {
        state.currentPage = firstContentIdx;
        history.replaceState(null, '', `#view/${objectId}/${firstContentIdx + 1}`);
      }
    }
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
  return reviewBadge(obj) + reasonChips(obj);
}

function reviewBadge(obj) {
  if (isReviewerUnrecorded(obj)) {
    return `<span class="badge-review badge-review-unrecorded" data-tooltip="${escapeHtml(REVIEWER_UNRECORDED_TIP)}">${escapeHtml(REVIEWER_UNRECORDED_LABEL)}</span>`;
  }
  if (isHumanChecked(obj)) {
    return `<span class="badge-review badge-review-approved" data-tooltip="Von einem Menschen am Faksimile gegengelesen und bei Bedarf korrigiert — gilt als verifiziert (Ground-Truth-fähig)">Mensch-geprüft${HUMAN_ICON}</span>`;
  }
  if (isAgentChecked(obj)) {
    return `<span class="badge-review badge-review-auto" data-tooltip="Bild-Text-Vergleich durch einen Claude-Vision-Agenten — kann stimmen, ersetzt aber keine menschliche Prüfung">Agent-geprüft${MACHINE_ICON}</span>`;
  }
  if (obj.needsReview === undefined) return '';
  if (obj.needsReview) {
    return `<span class="badge-review badge-review-unchecked" data-tooltip="Ungeprüft, zuerst sichten — von den Qualitätssignalen zur Sichtung priorisiert">Ungeprüft <span class="status-flag">⚠</span></span>`;
  }
  return `<span class="badge-review badge-review-unchecked" data-tooltip="Nur Pipeline-Selbsteinschätzung, noch von niemandem geprüft">Ungeprüft${MACHINE_ICON}</span>`;
}

/* Quality signals as visible chips, not just a tooltip: the triage list has to
   be readable without hovering. Each chip filters the catalog by that signal. */
function reasonChips(obj) {
  const reasons = obj.needsReviewReasons || [];
  if (reasons.length === 0) return '';
  const chips = reasons.map(r => {
    const label = REASON_SHORT_LABELS[r] || REASON_LABELS[r] || r;
    const tip = REASON_TOOLTIPS[r] || REASON_LABELS[r] || r;
    return `<button type="button" class="reason-chip" data-reason="${escapeHtml(r)}" data-tooltip="${escapeHtml(tip)} — klicken, um nur dieses Signal zu zeigen">${escapeHtml(label)}</button>`;
  }).join('');
  return `<span class="reason-chips">${chips}</span>`;
}

/* ===== Quality Rendering ===== */


/* ===== Stats Dashboard ===== */

function renderStats() {
  const el = document.getElementById('catalogStats');
  if (!el || state.catalog.length === 0) return;

  const total = state.catalog.length;

  // Aggregate all statistics in a single pass
  const perCol = {};
  for (const col of state.collections) perCol[col] = 0;
  const perGroup = {};
  const confDist = { high: 0, medium: 0, low: 0 };
  let humanCount = 0, agentCount = 0, unrecordedCount = 0, uncheckedCount = 0, priorityCount = 0;
  let totalPages = 0, totalContentPages = 0, totalBlankPages = 0;
  let totalChars = 0;
  let dwrSum = 0, dwrCount = 0;
  let consensusCount = 0;
  const consCatDist = {};

  for (const o of state.catalog) {
    perCol[o.collection] = (perCol[o.collection] || 0) + 1;
    const g = o.classification || o.groupLabel || '?';
    perGroup[g] = (perGroup[g] || 0) + 1;
    // mutually exclusive, same priority as renderReviewCell
    if (isReviewerUnrecorded(o)) unrecordedCount++;
    else if (isHumanChecked(o)) humanCount++;
    else if (o.reviewStatus === 'agent_verified') agentCount++;
    else if (o.needsReview !== undefined) { uncheckedCount++; if (o.needsReview) priorityCount++; }
    if (o.confidence) confDist[o.confidence] = (confDist[o.confidence] || 0) + 1;
    totalPages += o.pageCount || 0;
    totalContentPages += o.contentPages || 0;
    totalBlankPages += o.blankPages || 0;
    totalChars += (o.verification || {}).totalChars || 0;
    if (o.dwrScore > 0) { dwrSum += o.dwrScore; dwrCount++; }
    if (o.consensusCategory) {
      consensusCount++;
      consCatDist[o.consensusCategory] = (consCatDist[o.consensusCategory] || 0) + 1;
    }
  }

  const avgDwr = dwrCount > 0 ? Math.round((dwrSum / dwrCount) * 100) : 0;

  // Summary line: chips for collections
  const colChips = state.collections.map(c => {
    const label = collectionLabel(c);
    return `<span class="catalog__stats-chip"><strong>${perCol[c]}</strong> ${escapeHtml(label)}</span>`;
  }).join('');


  // Detail section: groups
  const groupEntries = Object.entries(perGroup).sort((a, b) => b[1] - a[1]);
  const groupItems = groupEntries.map(([g, n]) =>
    `<span class="catalog__stats-bar-item"><strong>${n}</strong> ${escapeHtml(g)}</span>`
  ).join('');

  // Confidence distribution
  const confItems = ['high', 'medium', 'low'].map(c => {
    if (!confDist[c]) return '';
    const cls = c === 'high' ? 'badge-markers-clean' : c === 'medium' ? 'badge-markers-some' : 'badge-markers-many';
    return `<span class="catalog__stats-bar-item"><span class="badge ${cls}">${confDist[c]}</span> ${c}</span>`;
  }).filter(Boolean).join('');

  // Page stats
  const colorChartPages = totalPages - totalContentPages - totalBlankPages;
  const pageItems = `
    <span class="catalog__stats-bar-item"><strong>${totalPages.toLocaleString('de')}</strong> Seiten</span>
    <span class="catalog__stats-bar-item"><strong>${totalContentPages.toLocaleString('de')}</strong> Inhalt</span>
    <span class="catalog__stats-bar-item"><strong>${totalBlankPages.toLocaleString('de')}</strong> Leer</span>
    ${colorChartPages > 0 ? `<span class="catalog__stats-bar-item"><strong>${colorChartPages}</strong> Farbskala</span>` : ''}
    <span class="catalog__stats-bar-item"><strong>${totalChars.toLocaleString('de')}</strong> Zeichen</span>`;

  // Review stats
  let reviewItems = '';
  if (state.hasReviewData) {
    reviewItems = `<span class="catalog__stats-bar-item"><strong>${humanCount}</strong> Mensch-geprüft</span>
      ${unrecordedCount > 0 ? `<span class="catalog__stats-bar-item"><strong>${unrecordedCount}</strong> ${escapeHtml(REVIEWER_UNRECORDED_LABEL)}</span>` : ''}
      <span class="catalog__stats-bar-item"><strong>${agentCount}</strong> Agent-geprüft</span>
      <span class="catalog__stats-bar-item"><strong>${uncheckedCount}</strong> Ungeprüft, davon <strong>${priorityCount}</strong> zuerst sichten</span>`;
  }

  // DWR + Consensus
  const dwrItem = dwrCount > 0
    ? `<span class="catalog__stats-bar-item"><strong>${avgDwr}%</strong> \u00D8 DWR (${dwrCount} Objekte)</span>`
    : '';

  let consItems = '';
  if (consensusCount > 0) {
    const cats = Object.entries(consCatDist).map(([cat, n]) =>
      `<span class="catalog__stats-bar-item"><strong>${n}</strong> ${CONSENSUS_LABELS[cat] || cat}</span>`
    ).join('');
    consItems = `<span class="catalog__stats-bar-item"><strong>${consensusCount}</strong> / ${total} mit Modellkonsensus</span>${cats}`;
  }

  const segments = [
    { key: 'unchecked', count: uncheckedCount, label: 'Ungeprüft', cls: 'curation-seg--unreviewed', tip: `Nur Pipeline-Selbsteinschätzung; ${priorityCount} davon von den Qualitätssignalen zur Sichtung priorisiert` },
    { key: 'agent', count: agentCount, label: 'Agent-geprüft', cls: 'curation-seg--agent', tip: 'Claude-Vision-Agent hat Bild und Transkript verglichen — kann stimmen, ersetzt keine menschliche Prüfung' },
    ...(unrecordedCount > 0 ? [{ key: 'unrecorded', count: unrecordedCount, label: REVIEWER_UNRECORDED_LABEL, cls: 'curation-seg--unrecorded', tip: REVIEWER_UNRECORDED_TIP }] : []),
    { key: 'human', count: humanCount, label: 'Mensch-geprüft', cls: 'curation-seg--approved', tip: 'Am Faksimile gegengelesen und bei Bedarf korrigiert — gilt als verifiziert (Ground-Truth-fähig)' }
  ];
  const curTotal = segments.reduce((s, x) => s + x.count, 0);
  const curationBarSegments = curTotal > 0
    ? segments.map(s => s.count > 0
        ? `<span class="curation-seg ${s.cls}" style="flex:${s.count}" data-tooltip="${escapeHtml(s.label)}: ${s.count} (${Math.round(s.count / curTotal * 100)}%) — ${escapeHtml(s.tip)}"></span>`
        : ''
      ).join('')
    : '';
  const curationLegend = curTotal > 0
    ? segments.map(s => {
        const pct = Math.round(s.count / curTotal * 100);
        return `<span class="curation-legend-item" data-tooltip="${escapeHtml(s.tip)}">
          <span class="curation-legend-swatch ${s.cls}"></span>
          <strong>${s.count}</strong>
          <span class="curation-legend-label">${s.label}</span>
          <span class="curation-legend-pct">${pct}\u202F%</span>
        </span>`;
      }).join('')
    : '';
  const curationBlock = state.hasReviewData && curTotal > 0 ? `
    <div class="catalog__stats-curation">
      <div class="catalog__stats-curation-head">
        <span class="catalog__stats-section-label">Editorial Progress</span>
      </div>
      <div class="curation-bar" role="img" aria-label="Editorial Progress: ${uncheckedCount} ungeprüft (${priorityCount} zuerst sichten), ${agentCount} Agent-geprüft, ${unrecordedCount} freigegeben ohne festgehaltene Prüfende, ${humanCount} Mensch-geprüft">${curationBarSegments}</div>
      <div class="curation-legend">${curationLegend}</div>
    </div>` : '';

  // Summary: only Total + collection chips. Review states live in Editorial Progress
  // above; Modellkonsensus in Details below. Avoid duplication.
  el.innerHTML = `${curationBlock}
    <div class="catalog__stats-summary">
      <span class="catalog__stats-total">${total} Objekte</span>
      <div class="catalog__stats-chips">${colChips}</div>
      <button type="button" class="catalog__stats-toggle" id="statsToggle" aria-expanded="false">Details &#9662;</button>
    </div>
    <div class="catalog__stats-details" id="statsDetails">
      <div class="catalog__stats-section">
        <div class="catalog__stats-section-label">Seiten &amp; Umfang</div>
        <div class="catalog__stats-bar">${pageItems}</div>
      </div>
      <div class="catalog__stats-section">
        <div class="catalog__stats-section-label">Nach Typ</div>
        <div class="catalog__stats-bar">${groupItems}</div>
      </div>
      <div class="catalog__stats-section">
        <div class="catalog__stats-section-label">Konfidenz</div>
        <div class="catalog__stats-bar">${confItems}</div>
      </div>
      ${reviewItems ? `<div class="catalog__stats-section">
        <div class="catalog__stats-section-label">Review</div>
        <div class="catalog__stats-bar">${reviewItems}${dwrItem ? ` ${dwrItem}` : ''}</div>
      </div>` : ''}
      ${consItems ? `<div class="catalog__stats-section">
        <div class="catalog__stats-section-label" data-tooltip="Zwei VLMs (Gemini Flash Lite + Flash) transkribieren dasselbe Objekt unabh\u00e4ngig voneinander. Die \u00dcbereinstimmung wird als CER zwischen den beiden Ergebnissen gemessen und als Kategorie (Verifiziert &lt; 3 %, Moderat &lt; 10 %, Abweichung, Divergent) abgelegt. Indikator f\u00fcr VLM-Stabilit\u00e4t, kein menschliches Review.">Modellkonsensus (Cross-Model) <span class="info-mark" aria-hidden="true">\u24d8</span></div>
        <div class="catalog__stats-bar">${consItems}</div>
      </div>` : ''}
    </div>`;

  el.classList.remove('is-hidden');
}

/* ===== Catalog Rendering ===== */

function applyFilters() {
  let list = state.catalog;

  for (const def of FILTER_DEFS) {
    const v = state.filters[def.key];
    if (v) list = list.filter(o => def.predicate(o, v));
  }
  if (state.searchQuery) {
    const q = state.searchQuery.toLowerCase();
    list = list.filter(o =>
      (o.titleClean || '').toLowerCase().includes(q) ||
      (o.signature || '').toLowerCase().includes(q) ||
      (o.pid || '').toLowerCase().includes(q) ||
      (o.ingestLabel || '').toLowerCase().includes(q)
    );
  }

  // Sort
  const field = state.sortField;
  const dir = state.sortAsc ? 1 : -1;
  const getValue = (o) => {
    if (field === 'classification') {
      return o.classification || o.groupLabel || '';
    }
    if (field === 'needsReview') {
      return o.needsReview ? 1 : 0;
    }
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

function renderCatalog() {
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
        || `Lieferung ${obj.ingestLabel}${obj.pidStatus ? ' — noch nicht im GAMS (Platzhalter-PID)' : ''}`;
      const ingestBadge = obj.ingestLabel
        ? `<span class="badge-ingest" data-tooltip="${escapeHtml(ingestTip)}" style="display:inline-block;margin-right:.4em;padding:.05em .45em;border-radius:.6em;background:#7a1f3d;color:#fff;font-size:.68em;font-weight:600;vertical-align:middle;letter-spacing:.02em;">${escapeHtml(obj.ingestLabel)}</span>`
        : '';
      html += `<tr data-id="${escapeHtml(obj.id)}" tabindex="0">
        <td class="col-thumb">${obj.thumbnail && (state.isLocal || !obj.thumbnail.startsWith('/local-image/')) ? `<img src="${escapeHtml(obj.thumbnail)}" loading="lazy" alt="">` : ''}</td>
        <td class="col-title" data-tooltip="${escapeHtml(obj.title)}">${ingestBadge}${titleFull}</td>
        <td class="col-sig">${escapeHtml(obj.signature)}</td>
        <td class="col-pid">${escapeHtml(obj.pid)}</td>
        <td class="col-collection">${collectionLabel(obj.collection)}</td>
        <td class="col-group" data-tooltip="${escapeHtml(obj.objecttyp || '')}">${escapeHtml(obj.classification || obj.groupLabel)} <span class="cell-sub" data-tooltip="${obj.contentPages || obj.pageCount || 0} Inhalt, ${obj.blankPages || 0} Leer">${obj.pageCount || '?'} S.</span></td>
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

  document.getElementById('prevPage').disabled = state.catalogPage === 0;
  document.getElementById('nextPage').disabled = state.catalogPage >= totalPages - 1;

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
const REVIEW_STATUS_LABELS = { human_verified: 'Mensch-gepr\u00fcft', reviewer_unrecorded: REVIEWER_UNRECORDED_LABEL, agent_verified: 'Agent-gepr\u00fcft', unchecked: 'Ungepr\u00fcft', priority: 'Zuerst sichten' };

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
  if (chips.length === 0) {
    el.innerHTML = '';
    return;
  }
  let html = chips.map(c => {
    const tip = c.title ? `${escapeHtml(c.title)} \u2014 Klick entfernt den Filter` : 'Filter entfernen';
    return `<button type="button" class="catalog__filter-chip" data-filter="${c.key}" title="${tip}">${escapeHtml(c.label)} <span class="catalog__filter-chip-x">\u00d7</span></button>`;
  }).join('');
  if (chips.length > 1) {
    html += `<button type="button" class="catalog__filter-chip catalog__filter-chip--reset" data-filter="reset-all" title="Alle Filter zur\u00fccksetzen">Alle zur\u00fccksetzen</button>`;
  }
  el.innerHTML = html;
}

function initCatalogFilters() {
  updateFilterOptions();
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
      <span class="viewer__meta-value viewer__meta-title">${escapeHtml(obj.titleClean || obj.label)}</span>
    </div>
    <div class="viewer__meta-item">
      <span class="viewer__meta-label">Sig.</span>
      <span class="viewer__meta-value">${escapeHtml(obj.signature)}</span>
    </div>
    ${obj.unit && obj.unit !== obj.signature && hasUnitTerm(obj.collection) ? `
    <div class="viewer__meta-item">
      <span class="viewer__meta-label">${escapeHtml(unitTerm(obj.collection))}</span>
      <a class="viewer__meta-link" href="#catalog?collection=${encodeURIComponent(obj.collection)}&unit=${encodeURIComponent(obj.unit)}" title="Alle Objekte aus ${escapeHtml(obj.unit)} im Katalog zeigen">${escapeHtml(obj.unit)}</a>
    </div>` : ''}
    <div class="viewer__meta-item">
      <a class="viewer__meta-link" href="${gamsUrl}" target="_blank" rel="noopener">${escapeHtml(obj.pid)}</a>
    </div>`;
}

function renderViewerContext(obj) {
  const ctx = document.getElementById('viewerContext');
  if (!ctx) return;
  const v = obj.verification || {};
  const qs = obj.quality_signals;
  const pi = PROMPT_INFO[obj.group];

  // Notes (per-page) and confidence notes (per-object)
  const page = (obj.pages || [])[state.currentPage];
  const pageNotes = page?.notes || '';
  const confNotes = obj.confidenceNotes || '';

  // Document info
  const docItems = [
    collectionLabel(obj.collection),
    escapeHtml(obj.classification || obj.groupLabel),
    pi ? `<span class="badge badge-prompt" data-tooltip="${escapeHtml(pi.tip)}">Prompt ${pi.letter}</span>` : '',
    escapeHtml(obj.lang),
    `<span class="viewer__ctx-model">${escapeHtml(obj.model)}</span>`,
  ].filter(Boolean).join(' \u00b7 ');

  // Quality
  const uncertain = v.uncertainCount || 0;
  const illegible = v.illegibleCount || 0;
  const qualItems = [];

  // Review status
  const approved = obj.reviewStatus === 'approved' || isObjectApproved(obj.id);
  if (isReviewerUnrecorded(obj)) {
    qualItems.push(`<span class="badge-review badge-review-unrecorded" data-tooltip="${escapeHtml(REVIEWER_UNRECORDED_TIP)}">${escapeHtml(REVIEWER_UNRECORDED_LABEL)}</span>`);
  } else if (obj.gtVerified || obj.reviewStatus === 'gt_verified') {
    qualItems.push(`<span class="badge-review badge-review-verified">Verifiziert${HUMAN_ICON}</span>`);
  } else if (approved) {
    qualItems.push(`<span class="badge-review badge-review-approved">Gepr\u00fcft${HUMAN_ICON}</span>`);
  } else if (obj.reviewStatus === 'agent_verified') {
    qualItems.push(`<span class="badge-review badge-review-auto">Auto-gepr\u00fcft${MACHINE_ICON}</span>`);
  } else if (obj.needsReview) {
    qualItems.push(`<span class="badge-review badge-review-flagged">Review n\u00f6tig${MACHINE_ICON}</span>`);
  } else if (obj.needsReview === false) {
    qualItems.push(`<span class="badge-review badge-review-unchecked">Ungepr\u00fcft${MACHINE_ICON}</span>`);
  }

  // Markers
  if (uncertain > 0 || illegible > 0) {
    const parts = [];
    if (uncertain > 0) parts.push(`${uncertain}\u00d7[?]`);
    if (illegible > 0) parts.push(`${illegible}\u00d7[...]`);
    const cls = (uncertain + illegible) >= 3 ? 'badge-markers-many' : 'badge-markers-some';
    qualItems.push(`<span class="badge badge-markers ${cls}">${parts.join(', ')}</span>`);
  }

  // DWR
  if (qs?.dwr_score > 0) {
    const pct = Math.round(qs.dwr_score * 100);
    const cls = pct >= 30 ? 'badge-dwr-good' : pct >= 15 ? 'badge-dwr-moderate' : 'badge-dwr-low';
    qualItems.push(`<span class="badge ${cls}" data-tooltip="Anteil der W\u00f6rter aus der Transkription, die im W\u00f6rterbuch stehen. Niedrig bei Eigennamen, Fremdsprachen, Abk\u00fcrzungen.">DWR ${pct}%${MACHINE_ICON}</span>`);
  }

  // Volume
  if (qs?.total_chars) {
    qualItems.push(`<span class="viewer__ctx-dim">${qs.total_chars.toLocaleString('de')} Z., ${qs.total_words || '?'} W.</span>`);
  }

  // Blank pages
  if (qs?.blank_pages > 0) {
    qualItems.push(`<span class="viewer__ctx-dim">Leer ${qs.blank_pages} / ${(qs.content_pages || 0) + qs.blank_pages}</span>`);
  }

  // Consensus
  let consHtml = '';
  if (obj.consensus) {
    const cat = obj.consensus.category || '';
    const catLabel = CONSENSUS_LABELS[cat] || cat.replace('consensus_', '');
    const cerPct = ((obj.consensus.effective_cer || 0) * 100).toFixed(1);
    const cls = 'badge-consensus-' + cat.replace('consensus_', '');
    consHtml = `<span class="badge badge-consensus ${cls}" data-tooltip="${CONSENSUS_TOOLTIPS[cat] || ''}">Modellkonsensus: ${catLabel} \u00b7 ${cerPct}%${MACHINE_ICON}</span>`;
  }

  // Review info
  let reviewHtml = '';
  // The stored name of an unrecorded review was set by the tool, so the badge
  // above is the whole statement and no name is shown.
  if (obj.review && !isReviewerUnrecorded(obj)) {
    reviewHtml = `<span class="viewer__ctx-dim">Gepr\u00fcft von ${escapeHtml(obj.review.reviewed_by || '?')}${obj.review.reviewed_at ? ', ' + new Date(obj.review.reviewed_at).toLocaleDateString('de-AT') : ''}</span>`;
  }

  // Build notes section
  let notesHtml = '';
  if (pageNotes || confNotes) {
    const parts = [];
    if (pageNotes) parts.push(`<span data-tooltip="VLM-generierte Seitenbeschreibung">${escapeHtml(pageNotes)}${MACHINE_ICON}</span>`);
    if (confNotes && confNotes !== pageNotes) parts.push(`<span data-tooltip="VLM-generierte Konfidenzeinsch\u00e4tzung">${escapeHtml(confNotes)}${MACHINE_ICON}</span>`);
    notesHtml = `<div class="viewer__ctx-notes">${parts.join(' \u2014 ')}</div>`;
  }

  ctx.innerHTML = `
    ${notesHtml}
    <div class="viewer__ctx-row">
      <span class="viewer__ctx-section">${docItems}</span>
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
  const anomalies = qs?.page_length_anomalies || [];
  const isAnomaly = anomalies.includes(state.currentPage);
  const anomalyMark = isAnomaly ? ` <span class="viewer__page-anomaly" data-tooltip="Seitenl\u00e4nge weicht stark vom Median ab">\u26A0</span>` : '';

  // Page type badge for non-content pages
  const page = pages[state.currentPage];
  const pageType = page?.type || 'content';
  let typeBadge = '';
  // Scans sent to the model but returned without text (quality_signals UNTRANSCRIBED_PREFIXES)
  const untranscribed = /^(Chunk-Fehler|Nicht transkribiert)/.test(page?.notes || '');
  if (untranscribed) typeBadge = ' <span class="badge-page-type badge-page-missing" data-tooltip="Dieser Scan kam ohne Transkription zurück — nicht leer, sondern ungelesen. Braucht einen Neulauf.">Nicht transkribiert</span>';
  else if (pageType === 'blank') typeBadge = ' <span class="badge-page-type badge-page-blank">Leer</span>';
  else if (pageType === 'color_chart') typeBadge = ' <span class="badge-page-type badge-page-chart">Farbskala</span>';

  // Per-page consensus agreement dot
  let agreementDot = '';
  if (obj?.consensus?.pages) {
    const cp = obj.consensus.pages[state.currentPage];
    if (cp && cp.agreement) {
      const cerLabel = cp.cer !== null && cp.cer !== undefined ? `, CER ${(cp.cer * 100).toFixed(1)}%` : '';
      const agreeLabel = { verified: 'Verifiziert', moderate: 'Moderat', review: 'Abweichung', divergent: 'Divergent', skipped: '\u00dcbersprungen' }[cp.agreement] || cp.agreement;
      agreementDot = ` <span class="viewer__page-agreement agreement-${cp.agreement}" data-tooltip="Modellkonsensus: ${agreeLabel}${cerLabel}"></span>`;
    }
  }

  // Scan overview: use quality_signals for accurate counts (color_chart pages filtered from pages[])
  let scanInfo = '';
  const blankCount = qs?.blank_pages || pages.filter(p => p.type === 'blank').length;
  const chartCount = qs?.color_chart_pages || 0;
  const originalScans = total + chartCount;
  if (blankCount > 0 || chartCount > 0) {
    const parts = [];
    if (chartCount > 0) parts.push(`${originalScans} Scans`);
    if (blankCount > 0) parts.push(`${blankCount} leer`);
    if (chartCount > 0) parts.push(`${chartCount} Farbskala`);
    scanInfo = ` <span class="viewer__scan-info" data-tooltip="${parts.join(', ')}">(${parts.join(', ')})</span>`;
  }

  const pageInfoEl = document.getElementById('pageInfo');
  pageInfoEl.innerHTML = `<span class="viewer__nav-unit">Seite</span><span class="viewer__page-info-text">${state.currentPage + 1} / ${total}${typeBadge}${agreementDot}${anomalyMark}${scanInfo}</span>`;
  pageInfoEl.style.cursor = total > 1 ? 'pointer' : '';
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
    min="1" max="${total}" value="${state.currentPage + 1}" />`;

  const input = document.getElementById('pageJumpInput');
  input.focus();
  input.select();

  const ac = new AbortController();
  const restore = () => { ac.abort(); renderViewerNav(); };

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
    }
    if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); restore(); }
  });
  input.addEventListener('blur', restore, { once: true, signal: ac.signal });
}

function renderViewerPage() {
  const obj = getViewerObject(state.currentObjectId);
  if (!obj) return;

  // Bildansicht nur bei einem echten Seiten- oder Objektwechsel zuruecksetzen.
  // renderViewerPage() laeuft auch beim Umschalten Lese-/Edit-Modus und nach
  // jedem Undo — ein Reset an dieser Stelle warf eine eingestellte Drehung weg,
  // sobald man auf "Edit" klickte. Die Drehung ueberlebt zusaetzlich den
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
    img.classList.remove('zoomed');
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
      img.alt = `${obj.titleClean || obj.label} — Seite ${state.currentPage + 1}`;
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

  // Update diff or GT review if active
  if (state.diffMode) renderDiffView();
  if (state.gtReviewMode) renderGtReview();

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
      base: edited ? edited.base ?? null : obj.review?.reviewed_at ?? null,
    };
  } else {
    renderReadMode(text, null, isPageEdited(obj, state.currentPage));
  }
}

function isOpenInTextarea(objectId, page) {
  return !!document.getElementById('transcriptionEdit')
    && state.editing?.objectId === objectId && state.editing.page === page;
}

function hasTypedText() {
  return document.getElementById('transcriptionEdit').value !== state.editing.text;
}

function renderReadMode(transcription, notes, isEdited) {
  const wrap = document.querySelector('.viewer__transcription-wrap');
  if (!wrap) return;
  const label = isEdited ? '<span class="viewer__modified-label">bearbeitet</span> ' : '';
  wrap.innerHTML = `${label}<div class="viewer__transcription" id="transcription">${renderTranscription(transcription)}</div>`;
}

function renderEditMode(transcription) {
  const wrap = document.querySelector('.viewer__transcription-wrap');
  if (!wrap) return;
  wrap.innerHTML = '<textarea class="viewer__transcription-edit" id="transcriptionEdit"></textarea>';
  document.getElementById('transcriptionEdit').value = transcription || '';
}

/* ----- Editorisches Markup (Annotationsprotokoll §3) -----
   Die Marker sind schnell falsch gesetzt: [?] gehoert ohne Leerzeichen ans Wort,
   Streichung und Einfuegung umschliessen eine Auswahl, [Marginalie:] gehoert ans
   Seitenende nach einer Leerzeile. Die Leiste macht genau das — statt dass die
   Regel beim Tippen aus dem Gedaechtnis rekonstruiert werden muss. */
const MARKUP_ACTIONS = {
  strike:      { wrap: ['~~', '~~'], placeholder: 'gestrichener Text' },
  insert:      { wrap: ['{', '}'], placeholder: 'eingefuegter Text' },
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
  btn?.classList.toggle('active', show);
  btn?.setAttribute('aria-pressed', String(show));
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
  setEdit(editKey(editing.objectId, editing.page), { transcription: textarea.value, base: editing.base });
  editing.text = textarea.value;
}

/* Stores the page open in the textarea. Resolves to true once nothing of it is unsaved. */
async function saveCurrentEdit() {
  if (!state.editMode || !state.isLocal || !state.editing) return false;
  keepTypedText();
  const { objectId, page } = state.editing;
  if (!state.editedTranscriptions.has(editKey(objectId, page))) return true;
  const reviewerName = ensureReviewer();
  return enqueue(objectId, async () => {
    const edit = state.editedTranscriptions.get(editKey(objectId, page));
    if (!edit) return false; // stored by an earlier task of the queue, or discarded
    if (edit.transcription === getViewerObject(objectId).pages[page].transcription) {
      setEdit(editKey(objectId, page), null); // typed back to the stored text
      showStoredState(objectId);
      return true;
    }
    return !!await sendReview(objectId, [page], reviewerName);
  });
}

function saveAndReport() {
  saveCurrentEdit().then(stored => { if (stored) showToast('Gespeichert (JSON)'); });
  updateEditButtons();
}

const CHANGED_SINCE_CLICK = 'Nicht freigegeben: Das Objekt wurde inzwischen geändert und ist jetzt neu geladen. Bitte vor der Freigabe erneut prüfen.';

/* Sends the unsaved texts of the given pages, or the bare status without any.
   Runs inside the queue of the object. Returns the answer, or null after telling
   the user what went wrong; the texts then stay unsaved. */
async function sendReview(objectId, pageIndices, reviewerName, status) {
  const catalogObj = state.catalog.find(o => o.id === objectId);
  const detail = getObjectDetail(catalogObj);
  const edits = pageIndices.map(i => [i, state.editedTranscriptions.get(editKey(objectId, i))]);
  // The state the texts were typed against. The current one would overwrite
  // what someone else has saved since.
  const expected = (edits.length ? edits[0][1].base : detail.review?.reviewed_at) ?? null;
  const payload = {
    object_id: catalogObj.pid.replace('o:', 'o_'),
    collection: catalogObj.collection,
    reviewed_by: reviewerName,
    expected_reviewed_at: expected,
  };
  if (status) payload.status = status;
  if (edits.length) {
    payload.pages = edits.map(([i, edit]) => ({
      page: detail.pages[i].page ?? (i + 1),
      page_position: detail.pages[i].page_position,
      transcription: edit.transcription,
    }));
  }

  let resp;
  try {
    resp = await fetch(edits.length ? '/api/edit' : '/api/approve', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
  } catch {
    showToast(`Speichern fehlgeschlagen: Server nicht erreichbar. ${edits.length ? whereTextIsKept() : ''}`, 12000);
    return null;
  }
  const answer = await resp.json().catch(() => ({}));
  if (answer.conflict) {
    markUnseenChange(detail);
    await refreshFromResults(catalogObj);
    showStoredState(objectId);
    if (edits.length && !edits.some(([i]) => state.editedTranscriptions.has(editKey(objectId, i)))) {
      showToast('Dein Text ist bereits gespeichert. Das Objekt wurde inzwischen geändert und ist jetzt neu geladen.', 12000);
      return null;
    }
    showToast(edits.length
      ? `Konflikt (409): Das Objekt wurde inzwischen geändert. ${whereTextIsKept()} Um ihn zu übernehmen, kopieren, im Edit-Modus „↶ Seite“ wählen und in den aktuellen Text einarbeiten.`
      : CHANGED_SINCE_CLICK, 12000);
    return null;
  }
  if (!resp.ok || !answer.ok) {
    showToast(`Speichern fehlgeschlagen: ${answer.error || `HTTP ${resp.status}`} ${edits.length ? whereTextIsKept() : ''}`, 12000);
    return null;
  }

  ownSaves.set(`${objectId}|${expected}`, answer.reviewed_at);
  for (const [i, edit] of edits) {
    const page = detail.pages[i];
    if (page.transcription !== edit.transcription) page.original ??= page.transcription;
    page.transcription = edit.transcription;
    if (page.original === page.transcription) delete page.original;
    // A text typed on during the request is an entry of its own and stays unsaved.
    if (state.editedTranscriptions.get(editKey(objectId, i)) === edit) setEdit(editKey(objectId, i), null);
  }
  // Own texts typed against the same state move on with the own save.
  for (const i of unsavedPages(objectId)) {
    const edit = state.editedTranscriptions.get(editKey(objectId, i));
    if ((edit.base ?? null) === expected) setEdit(editKey(objectId, i), { ...edit, base: answer.reviewed_at });
  }
  if (state.editing?.objectId === objectId && state.editing.base === expected) state.editing.base = answer.reviewed_at;

  detail.review ??= {};
  Object.assign(detail.review, {
    reviewed_at: answer.reviewed_at,
    status: answer.status,
    reviewed_by: reviewerName || detail.review.reviewed_by,
    edited_pages: answer.edited_pages ?? detail.review.edited_pages,
  });
  clearReviewerUnrecorded(objectId, detail, reviewerName);
  showStoredState(objectId);
  return answer;
}

/* The object on the screen after its stored state has changed. */
function showStoredState(objectId) {
  if (state.currentObjectId !== objectId) return;
  renderPageText(getViewerObject(objectId));
  updateEditButtons();
}

function updateEditButtons() {
  const editBtn = document.getElementById('editBtn');
  const jsonBtn = document.getElementById('saveBtn');
  const editSaveBtn = document.getElementById('editSaveBtn');
  const undoPageBtn = document.getElementById('editUndoPageBtn');
  const discardBtn = document.getElementById('discardBtn');
  const indicator = document.getElementById('editIndicator');
  const statusBar = document.getElementById('editStatus');

  const currentObj = state.currentObjectId ? getViewerObject(state.currentObjectId) : null;
  const objCount = (currentObj?.pages || []).filter((_, i) => isPageEdited(currentObj, i)).length;
  const unsavedCount = currentObj ? unsavedPages(currentObj.id).length : 0;
  const hasPageEdit = !!currentObj && isPageEdited(currentObj, state.currentPage);
  const canTranscribeEdit = hasTranscribedPages(currentObj);

  if (!state.isLocal) {
    editBtn.disabled = true;
    editBtn.dataset.tooltip = 'Lokal starten für Edit-Modus: python -m http.server 8000';
    jsonBtn.disabled = true;
    jsonBtn.dataset.tooltip = 'Lokal starten für Export: python -m http.server 8000';
  } else if (!canTranscribeEdit) {
    editBtn.disabled = true;
    editBtn.dataset.tooltip = 'Nicht bearbeitbar: Objekt hat keine transkribierten Seiten';
    jsonBtn.disabled = false;
    jsonBtn.dataset.tooltip = 'Korrekturen als JSON herunterladen';
  } else {
    editBtn.disabled = false;
    editBtn.dataset.tooltip = state.editMode ? 'Zurück zur Leseansicht' : 'Transkription bearbeiten';
    jsonBtn.disabled = false;
    jsonBtn.dataset.tooltip = 'Korrekturen als JSON herunterladen';
  }

  editBtn.classList.toggle('active', state.editMode);
  indicator.classList.toggle('visible', objCount > 0);

  // Show save/undo only in edit mode
  editSaveBtn.classList.toggle('is-hidden', !state.editMode);
  undoPageBtn.classList.toggle('is-hidden', !(state.editMode && hasPageEdit));
  discardBtn.classList.toggle('is-hidden', !(unsavedCount > 0 && state.isLocal));

  // Markup-Leiste nur im Edit-Modus — sie schreibt in die Textarea
  document.getElementById('markupBar')
    ?.classList.toggle('is-hidden', !(state.editMode && state.isLocal));

  // Edit status bar
  if (statusBar) {
    if (objCount > 0) {
      const pageLabel = objCount === 1 ? 'Seite' : 'Seiten';
      statusBar.innerHTML = `
        <span class="viewer__edit-status-icon">&#9998;</span>
        <span class="viewer__edit-status-text">
          <strong>${objCount} ${pageLabel}</strong> bearbeitet an diesem Objekt${unsavedCount ? `, davon ${unsavedCount} nicht gespeichert` : ''}
        </span>
        <span class="viewer__edit-status-storage">JSON · results/</span>`;
      statusBar.classList.remove('is-hidden');
    } else {
      statusBar.classList.add('is-hidden');
    }
  }

  // Diff button: show inline consensus status when available
  const diffBtn = document.getElementById('diffBtn');
  if (diffBtn) {
    const consensus = state.currentObjectId ? getConsensusData(state.currentObjectId) : null;
    const hasConsensus = consensus && consensus.pages && consensus.pages.length > 0;
    diffBtn.disabled = !hasConsensus;
    if (hasConsensus) {
      const cerPct = ((consensus.effective_cer || 0) * 100).toFixed(1);
      const agrPct = Math.round((1 - (consensus.effective_cer || 0)) * 100);
      const catShort = (consensus.category || '').replace('consensus_', '');
      diffBtn.innerHTML = `&#8700; Diff <span class="diff-btn__status diff-btn__status--${catShort}">${agrPct}%</span>`;
      diffBtn.dataset.tooltip = `Modellkonsensus: ${CONSENSUS_LABELS[consensus.category] || catShort} \u00b7 CER ${cerPct}%`;
    } else {
      diffBtn.innerHTML = '&#8700; Diff';
      diffBtn.dataset.tooltip = 'Kein Modellkonsensus-Vergleich verf\u00fcgbar';
    }
  }

  // GT Review button: show only when GT data exists and running locally
  const gtBtn = document.getElementById('reviewGtBtn');
  if (gtBtn) {
    const gt = state.currentObjectId ? getGtDraft(state.currentObjectId) : null;
    gtBtn.classList.toggle('is-hidden', !(gt && state.isLocal));
    gtBtn.classList.toggle('gt-active', state.gtReviewMode);
  }

  // Approve button: show when local, disable when object has no transcribed pages
  const approveBtn = document.getElementById('approveBtn');
  if (approveBtn) {
    approveBtn.classList.toggle('is-hidden', !state.isLocal);
    const approved = state.currentObjectId && isObjectApproved(state.currentObjectId);
    approveBtn.disabled = !canTranscribeEdit;
    approveBtn.classList.toggle('approved', approved);
    approveBtn.innerHTML = approved ? '&#10003; Gepr\u00fcft' : '&#10003; Approve';
    approveBtn.dataset.tooltip = !canTranscribeEdit
      ? 'Nicht freigebbar: Objekt hat keine transkribierten Seiten'
      : approved
        ? 'Klick um Approval zu entfernen. Mit nicht gespeichertem Text: speichern und erneut freigeben'
        : 'Objekt als korrekt transkribiert markieren';
  }

  // GT Verify button: show when local, disable when object has no transcribed pages
  const gtVerifyBtn = document.getElementById('gtVerifyBtn');
  if (gtVerifyBtn) {
    gtVerifyBtn.classList.toggle('is-hidden', !state.isLocal);
    const gtv = state.currentObjectId && state.approvals.get(state.currentObjectId)?.gt_verified;
    gtVerifyBtn.disabled = !canTranscribeEdit;
    gtVerifyBtn.classList.toggle('approved', !!gtv);
    gtVerifyBtn.innerHTML = gtv ? '&#9733; GT Verified' : '&#9733; GT Verify';
    if (!canTranscribeEdit) {
      gtVerifyBtn.dataset.tooltip = 'Nicht freigebbar: Objekt hat keine transkribierten Seiten';
    }
  }
}

/* ===== Export ===== */

function buildExportJson(objectId) {
  const catalogObj = state.catalog.find(o => o.id === objectId);
  const fullObj = getViewerObject(objectId);
  if (!catalogObj || !fullObj) return null;

  const pages = (fullObj.pages || []).map((page, i) => {
    const key = editKey(objectId, i);
    const edited = state.editedTranscriptions.get(key);
    const entry = {
      page: page.page || i + 1,
      transcription: edited ? edited.transcription : page.transcription,
      notes: page.notes,
      edited: isPageEdited(fullObj, i),
    };
    if (page.page_position != null) {
      entry.page_position = page.page_position;
    }
    return entry;
  });

  const approval = state.approvals.get(objectId);
  return {
    pid: catalogObj.pid,
    object_id: catalogObj.id.replace(/_gemini.*$/, ''),
    signature: catalogObj.signature,
    collection: catalogObj.collection,
    title: catalogObj.titleClean || catalogObj.title,
    model: catalogObj.model,
    pages,
    reviewed: !!approval,
    reviewed_by: approval?.reviewed_by || null,
    reviewed_at: approval?.reviewed_at || null,
    exported_at: new Date().toISOString(),
    source: 'szd-htr-viewer',
  };
}

function downloadJson(objectId) {
  const data = buildExportJson(objectId);
  if (!data) return;

  const filename = `${data.object_id}_${new Date().toISOString().slice(0, 16).replace(/[:.]/g, '-')}.json`;
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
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

function imgViewZoom(delta, clientX, clientY) {
  const panel = document.getElementById('imgPanel');
  const img = document.getElementById('faksimile');
  if (!panel || !img) return;

  const oldScale = imgView.scale;
  const factor = delta > 0 ? imgView.ZOOM_STEP : 1 / imgView.ZOOM_STEP;
  imgView.scale = Math.min(imgView.MAX_SCALE, Math.max(imgView.MIN_SCALE, oldScale * factor));

  // Zoom toward cursor position
  if (clientX !== undefined && clientY !== undefined) {
    const rect = panel.getBoundingClientRect();
    const cx = clientX - rect.left;
    const cy = clientY - rect.top;
    const ratio = imgView.scale / oldScale;
    imgView.panX = cx - ratio * (cx - imgView.panX);
    imgView.panY = cy - ratio * (cy - imgView.panY);
  }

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

function renderLayoutOverlay() {
  const svg = document.getElementById('layoutOverlay');
  const panel = document.getElementById('imgPanel');
  if (!svg) return;

  if (!state.layoutVisible) {
    svg.classList.add('is-hidden');
    panel?.querySelector('.viewer__layout-legend')?.remove();
    return;
  }

  const obj = getViewerObject(state.currentObjectId);
  const page = obj?.pages?.[state.currentPage];
  const regions = page?.layout_regions || [];

  if (!regions.length) {
    svg.classList.add('is-hidden');
    panel?.querySelector('.viewer__layout-legend')?.remove();
    return;
  }

  svg.classList.remove('is-hidden');
  syncLayoutOverlayPosition();

  let html = '';
  const typesUsed = new Set();
  for (const r of regions) {
    const [x, y, w, h] = r.bbox;
    const cls = `layout-region--${r.type}`;
    typesUsed.add(r.type);
    html += `<rect x="${x}" y="${y}" width="${w}" height="${h}" class="${cls}"><title>${escapeHtml(r.label || r.type)} (${r.type}, #${r.reading_order})</title></rect>`;
    html += `<text x="${x + 0.5}" y="${y + 2}" class="layout-region-label">${r.reading_order}</text>`;
  }
  svg.innerHTML = html;

  // Legend
  panel?.querySelector('.viewer__layout-legend')?.remove();
  const typeLabels = { paragraph: 'Paragraph', heading: 'Heading', list: 'Liste', table: 'Tabelle', marginalia: 'Marginalie' };
  let legend = '<div class="viewer__layout-legend">';
  for (const t of ['paragraph', 'heading', 'list', 'table', 'marginalia']) {
    if (!typesUsed.has(t)) continue;
    legend += `<span class="viewer__layout-legend-item"><span class="viewer__layout-legend-swatch swatch--${t}"></span>${typeLabels[t]}</span>`;
  }
  legend += '</div>';
  panel?.insertAdjacentHTML('beforeend', legend);
}

function toggleLayoutOverlay() {
  state.layoutVisible = !state.layoutVisible;
  const btn = document.getElementById('navLayoutBtn');
  btn?.classList.toggle('viewer__nav-btn--layout-active', state.layoutVisible);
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

/* ===== Diff View (Cross-Model Verification) ===== */

// Word-level LCS diff
function diffWords(textA, textB) {
  const wordsA = (textA || '').split(/(\s+)/);
  const wordsB = (textB || '').split(/(\s+)/);

  // LCS on non-whitespace tokens
  const tokA = wordsA.filter(w => w.trim());
  const tokB = wordsB.filter(w => w.trim());

  const m = tokA.length;
  const n = tokB.length;

  // DP table for LCS
  const dp = Array.from({ length: m + 1 }, () => new Uint16Array(n + 1));
  for (let i = 1; i <= m; i++) {
    for (let j = 1; j <= n; j++) {
      if (tokA[i - 1] === tokB[j - 1]) {
        dp[i][j] = dp[i - 1][j - 1] + 1;
      } else {
        dp[i][j] = Math.max(dp[i - 1][j], dp[i][j - 1]);
      }
    }
  }

  // Backtrack
  const ops = [];
  let i = m, j = n;
  while (i > 0 || j > 0) {
    if (i > 0 && j > 0 && tokA[i - 1] === tokB[j - 1]) {
      ops.unshift({ type: 'match', wordA: tokA[i - 1], wordB: tokB[j - 1] });
      i--; j--;
    } else if (j > 0 && (i === 0 || dp[i][j - 1] >= dp[i - 1][j])) {
      ops.unshift({ type: 'insert', wordB: tokB[j - 1] });
      j--;
    } else {
      ops.unshift({ type: 'delete', wordA: tokA[i - 1] });
      i--;
    }
  }

  return ops;
}

function computeDiffStats(ops) {
  let matches = 0, divergent = 0;
  for (const op of ops) {
    if (op.type === 'match') matches++;
    else divergent++;
  }
  const total = matches + divergent;
  const pct = total > 0 ? Math.round((matches / total) * 100) : 100;
  return { matches, divergent, total, agreementPct: pct };
}

function getConsensusData(objectId) {
  const obj = getViewerObject(objectId);
  return obj?.consensus || null;
}

function renderDiffView() {
  const diffPanel = document.getElementById('diffPanel');
  const diffContent = document.getElementById('diffContent');
  const diffStats = document.getElementById('diffStats');
  if (!diffPanel || !diffContent) return;

  // Update tab availability
  const editsTab = document.querySelector('[data-diff-tab="edits"]');
  if (editsTab) {
    editsTab.disabled = !hasAnyEditHistory(state.currentObjectId);
  }

  // Route to edit diff if that tab is active
  if (state.diffTab === 'edits') {
    renderEditDiffView();
    return;
  }

  const consensus = getConsensusData(state.currentObjectId);
  if (!consensus || !consensus.pages) {
    diffContent.innerHTML = '<div class="placeholder-message">Kein Modellkonsensus-Vergleich für dieses Objekt verfügbar.</div>';
    if (diffStats) diffStats.innerHTML = '';
    return;
  }

  const pageData = consensus.pages[state.currentPage];
  if (!pageData || pageData.agreement === 'skipped') {
    const reason = pageData?.agreement === 'skipped' ? 'Seite übersprungen (leer/Farbskala).' : 'Keine Daten für diese Seite.';
    diffContent.innerHTML = `<div class="placeholder-message">${reason}</div>`;
    if (diffStats) diffStats.innerHTML = '';
    return;
  }

  const textA = pageData.transcription_a || '';
  const textB = pageData.transcription_b || '';

  if (!textA && !textB) {
    diffContent.innerHTML = '<div class="placeholder-message">Keine Transkription auf dieser Seite.</div>';
    if (diffStats) diffStats.innerHTML = '';
    return;
  }

  const ops = diffWords(textA, textB);
  const stats = computeDiffStats(ops);

  // CER info for this page
  const cerInfo = pageData.cer !== null && pageData.cer !== undefined
    ? `<span>CER ${(pageData.cer * 100).toFixed(1)}%</span>` : '';
  const overallCer = consensus.effective_cer !== undefined
    ? `<span data-tooltip="Character Error Rate \u00fcber alle Seiten">Gesamt-CER: ${(consensus.effective_cer * 100).toFixed(1)}%</span>` : '';

  diffStats.innerHTML = `
    <span class="diff__stats-agreement">${stats.agreementPct}% Übereinstimmung</span>
    <span>${stats.matches} gleich, <span class="diff__stats-divergent">${stats.divergent} abweichend</span></span>
    ${cerInfo}${overallCer}`;

  // Provider labels from consensus data
  const nameA = consensus.model_a || 'Modell A';
  const nameB = consensus.model_b || 'Modell B';

  // Build side-by-side columns
  let htmlA = '';
  let htmlB = '';

  for (const op of ops) {
    if (op.type === 'match') {
      const escaped = escapeHtml(op.wordA);
      htmlA += `<span class="diff__word diff__word--match">${escaped}</span> `;
      htmlB += `<span class="diff__word diff__word--match">${escaped}</span> `;
    } else if (op.type === 'delete') {
      htmlA += `<span class="diff__word diff__word--only-a" data-tooltip="Nur in A">${escapeHtml(op.wordA)}</span> `;
    } else if (op.type === 'insert') {
      htmlB += `<span class="diff__word diff__word--only-b" data-tooltip="Nur in B">${escapeHtml(op.wordB)}</span> `;
    }
  }

  diffContent.innerHTML = `
    <div class="diff__side-by-side">
      <div class="diff__column">
        <div class="diff__column-header">A — ${escapeHtml(nameA)}</div>
        ${htmlA}
      </div>
      <div class="diff__column">
        <div class="diff__column-header">B — ${escapeHtml(nameB)}</div>
        ${htmlB}
      </div>
    </div>
    <div class="diff__legend">
      <span class="diff__legend-item"><span class="diff__legend-swatch diff__legend-swatch--a"></span> Nur in A</span>
      <span class="diff__legend-item"><span class="diff__legend-swatch diff__legend-swatch--b"></span> Nur in B</span>
      <span class="diff__legend-item"><span class="diff__legend-swatch diff__legend-swatch--match"></span> Übereinstimmung</span>
    </div>`;
}

function toggleDiffMode() {
  // Exit edit mode if active
  if (state.editMode) {
    saveCurrentEdit();
    state.editMode = false;
    renderViewerPage();
    updateEditButtons();
  }

  if (state.diffMode) {
    resetDiffMode();
    return;
  }

  state.diffMode = true;
  // Hide only text panel; image panel stays visible
  document.getElementById('textPanel').classList.add('is-hidden');
  document.getElementById('panelLabelRight').textContent = 'Diff (Cross-Model)';
  document.getElementById('diffPanel').classList.remove('is-hidden');
  document.getElementById('diffBtn').classList.add('active');

  // Update provider labels from consensus data
  const consensus = getConsensusData(state.currentObjectId);
  if (consensus) {
    const labelA = document.querySelector('.diff__provider-a');
    const labelB = document.querySelector('.diff__provider-b');
    if (labelA) labelA.textContent = `A: ${consensus.model_a || 'Modell A'}`;
    if (labelB) labelB.textContent = `B: ${consensus.model_b || 'Modell B'}`;
  }

  renderDiffView();
}

function switchDiffTab(tab) {
  state.diffTab = tab;
  document.querySelectorAll('.diff__tab').forEach(btn => {
    btn.classList.toggle('active', btn.dataset.diffTab === tab);
  });
  document.getElementById('diffHeaderConsensus').classList.toggle('is-hidden', tab !== 'consensus');
  document.getElementById('diffHeaderEdits').classList.toggle('is-hidden', tab !== 'edits');
  renderDiffView();
}

function getEditHistory(objectId, pageIndex) {
  const obj = getViewerObject(objectId);
  if (!obj || !obj.pages) return null;
  const page = obj.pages[pageIndex];
  if (!page || !page.edit_history || page.edit_history.length === 0) return null;
  return page.edit_history;
}

function hasAnyEditHistory(objectId) {
  const obj = getViewerObject(objectId);
  if (!obj || !obj.pages) return false;
  return obj.pages.some(p => p.edit_history && p.edit_history.length > 0);
}

function renderEditDiffView() {
  const diffContent = document.getElementById('diffContent');
  const diffStatsEdits = document.getElementById('diffStatsEdits');
  if (!diffContent) return;

  const history = getEditHistory(state.currentObjectId, state.currentPage);
  if (!history || history.length === 0) {
    diffContent.innerHTML = '<div class="placeholder-message">Keine Korrekturen auf dieser Seite.</div>';
    if (diffStatsEdits) diffStatsEdits.innerHTML = '';
    return;
  }

  // Use the first (oldest) edit_history entry as the original
  const entry = history[0];
  const obj = getViewerObject(state.currentObjectId);
  const currentText = obj.pages[state.currentPage]?.transcription || '';
  const originalText = entry.original_transcription || '';

  const ops = diffWords(originalText, currentText);
  const stats = computeDiffStats(ops);

  // Meta info
  const source = entry.source === 'agent' ? 'Agent' : 'Mensch';
  const editedBy = entry.edited_by || 'Unbekannt';
  const editedAt = entry.edited_at ? new Date(entry.edited_at).toLocaleDateString('de-AT') : '';

  if (diffStatsEdits) {
    diffStatsEdits.innerHTML = `
      <span class="diff__stats-divergent">${stats.divergent} Änderung${stats.divergent !== 1 ? 'en' : ''}</span>
      <span>${stats.matches} unverändert</span>`;
  }

  // Build side-by-side
  let htmlA = '', htmlB = '';
  for (const op of ops) {
    if (op.type === 'match') {
      const escaped = escapeHtml(op.wordA);
      htmlA += `<span class="diff__word diff__word--match">${escaped}</span> `;
      htmlB += `<span class="diff__word diff__word--match">${escaped}</span> `;
    } else if (op.type === 'delete') {
      htmlA += `<span class="diff__word diff__word--edit-old" data-tooltip="Entfernt">${escapeHtml(op.wordA)}</span> `;
    } else if (op.type === 'insert') {
      htmlB += `<span class="diff__word diff__word--edit-new" data-tooltip="Hinzugefügt">${escapeHtml(op.wordB)}</span> `;
    }
  }

  diffContent.innerHTML = `
    <div class="diff__edit-meta">Korrigiert von <strong>${escapeHtml(editedBy)}</strong> (${source})${editedAt ? ' am ' + editedAt : ''}</div>
    <div class="diff__side-by-side">
      <div class="diff__column">
        <div class="diff__column-header">Original (VLM)</div>
        ${htmlA}
      </div>
      <div class="diff__column">
        <div class="diff__column-header">Korrigiert</div>
        ${htmlB}
      </div>
    </div>
    <div class="diff__legend">
      <span class="diff__legend-item"><span class="diff__legend-swatch diff__legend-swatch--edit-old"></span> Entfernt</span>
      <span class="diff__legend-item"><span class="diff__legend-swatch diff__legend-swatch--edit-new"></span> Korrigiert</span>
      <span class="diff__legend-item"><span class="diff__legend-swatch diff__legend-swatch--match"></span> Unverändert</span>
    </div>`;
}

/* ===== GT Review Mode ===== */

async function loadGtData() {
  if (state.gtData) return state.gtData;
  try {
    const resp = await fetch('data/groundtruth.json');
    if (!resp.ok) return null;
    state.gtData = await resp.json();
    return state.gtData;
  } catch { return null; }
}

function getGtDraft(objectId) {
  if (!state.gtData) return null;
  return (state.gtData.objects || []).find(g => g.id === objectId);
}

function loadGtReviewsFromStorage() {
  if (!state.isLocal) return;
  try {
    const raw = localStorage.getItem(LS_GT_KEY);
    if (raw) {
      const entries = JSON.parse(raw);
      state.gtReviews = new Map(entries);
    }
  } catch { /* ignore */ }
}

function saveGtReviewsToStorage() {
  if (!state.isLocal) return;
  localStorage.setItem(LS_GT_KEY, JSON.stringify([...state.gtReviews]));
}

/* ===== Approvals ===== */

function loadApprovalsFromStorage() {
  try {
    const raw = localStorage.getItem(LS_APPROVE_KEY);
    if (raw) state.approvals = new Map(JSON.parse(raw));
  } catch { /* ignore */ }
}

function saveApprovalsToStorage() {
  try {
    localStorage.setItem(LS_APPROVE_KEY, JSON.stringify([...state.approvals]));
  } catch { /* ignore */ }
}

function isObjectApproved(objectId) {
  return state.approvals.has(objectId);
}

function toggleObjectApproval(objectId) {
  const obj = getViewerObject(objectId);
  keepTypedText();
  const isRemoving = state.approvals.has(objectId) && !unsavedPages(objectId).length;
  if (!isRemoving && !hasTranscribedPages(obj)) {
    showToast('Objekt hat keine transkribierten Seiten und kann nicht freigegeben werden.', 5000);
    return;
  }
  if (isRemoving) {
    state.approvals.delete(objectId);
    showToast('Approval entfernt');
    saveApprovalsToStorage();
    updateEditButtons();
    renderViewerNav();
    return;
  }

  approveObject(objectId, 'approved');
}

function gtVerifyObject(objectId) {
  const obj = getViewerObject(objectId);
  if (!obj) return;
  if (!hasTranscribedPages(obj)) {
    showToast('Objekt hat keine transkribierten Seiten und kann nicht verifiziert werden.', 5000);
    return;
  }
  const contentPages = obj.pages.filter(p => p.type === 'content');
  if (!confirm(`GT Verify: ${contentPages.length} Content-Seiten als Ground Truth verifizieren?\n\nDas setzt den hoechsten Review-Status (gt_verified).\nNur verwenden, wenn ALLE Seiten zeichengenau gegen das Faksimile geprueft wurden.`)) return;
  approveObject(objectId, 'gt_verified');
}

/* Approval covers the text on the screen, so unsaved texts go along. */
function approveObject(objectId, status) {
  keepTypedText();
  const obj = getViewerObject(objectId);
  if (!confirmUnseenChange(obj)) return;
  const seen = obj.review?.reviewed_at ?? null;
  const reviewerName = ensureReviewer();
  return enqueue(objectId, async () => {
    const unsaved = unsavedPages(objectId);
    const current = getViewerObject(objectId).review?.reviewed_at ?? null;
    const outdated = unsaved.filter(i => (state.editedTranscriptions.get(editKey(objectId, i)).base ?? null) !== current);
    if (outdated.length) {
      showToast(`Nicht freigegeben: Auf Seite ${outdated.map(i => i + 1).join(', ')} steht ein Text zu einem älteren Stand des Objekts. ${whereTextIsKept()} Bitte dort zuerst mit dem aktuellen Text abgleichen.`, 12000);
      updateEditButtons();
      return;
    }
    if (seen !== current && afterOwnSaves(objectId, seen) !== current) {
      showToast(CHANGED_SINCE_CLICK, 12000);
      return;
    }
    const answer = await sendReview(objectId, unsaved, reviewerName, status);
    if (!answer) return;
    delete getObjectDetail(state.catalog.find(o => o.id === objectId)).unseenPages;
    state.approvals.set(objectId, {
      approved: true,
      ...(status === 'gt_verified' && { gt_verified: true }),
      reviewed_by: reviewerName || 'Unbekannt',
      reviewed_at: answer.reviewed_at,
    });
    saveApprovalsToStorage();
    updateEditButtons();
    renderViewerNav();
    showToast(status === 'gt_verified' ? 'Objekt als Ground Truth verifiziert \u2713' : 'Objekt als gepr\u00fcft markiert \u2713');
  });
}

function toggleGtReview() {
  if (state.editMode) { saveCurrentEdit(); state.editMode = false; }
  if (state.diffMode) { resetDiffMode(); }

  state.gtReviewMode = !state.gtReviewMode;
  const btn = document.getElementById('reviewGtBtn');
  btn.classList.toggle('gt-active', state.gtReviewMode);

  if (state.gtReviewMode) {
    document.getElementById('textPanel').classList.add('is-hidden');
    document.getElementById('panelLabelRight').textContent = 'GT Review';
    document.getElementById('diffPanel').classList.remove('is-hidden');
    renderGtReview();
  } else {
    document.getElementById('textPanel').classList.remove('is-hidden');
    document.getElementById('panelLabelRight').textContent = 'Transkription';
    document.getElementById('diffPanel').classList.add('is-hidden');
    renderViewerPage();
  }
}

function renderGtReview() {
  const diffContent = document.getElementById('diffContent');
  const diffStats = document.getElementById('diffStats');
  if (!diffContent) return;

  const gt = getGtDraft(state.currentObjectId);
  if (!gt) {
    diffContent.innerHTML = '<p>Kein GT-Draft verfuegbar.</p>';
    diffStats.innerHTML = '';
    return;
  }

  const pageIdx = state.currentPage;
  const gtPage = (gt.pages || [])[pageIdx];
  if (!gtPage) {
    diffContent.innerHTML = '<p>Keine Daten fuer diese Seite.</p>';
    return;
  }

  const source = gtPage.source || 'unknown';
  const variants = gtPage.variants || {};
  const reviewKey = `${state.currentObjectId}:${pageIdx}`;
  const existingReview = state.gtReviews.get(reviewKey);

  // Source badge
  const sourceClass = source === 'consensus_3of3' ? 'gt-source--consensus'
    : source === 'majority_2of3' ? 'gt-source--majority'
    : source === 'skipped' ? 'gt-source--skipped'
    : 'gt-source--pro';
  const sourceLabel = source === 'consensus_3of3' ? '3/3 Modellkonsensus'
    : source === 'majority_2of3' ? '2/3 Mehrheit'
    : source === 'skipped' ? 'Uebersprungen'
    : 'Pro only';

  // Stats
  const stats = gt.merge_stats || {};
  diffStats.innerHTML = `<span class="gt-review-panel__source ${sourceClass}">${sourceLabel}</span>
    <span class="gt-review-panel__stats">
      ${stats.consensus_3of3 || 0} Modellkonsensus \u00b7 ${stats.majority_2of3 || 0} Mehrheit \u00b7 ${stats.pro_only || 0} Pro \u00b7 ${stats.skipped || 0} Skip
    </span>`;

  if (source === 'skipped') {
    diffContent.innerHTML = `<div class="gt-review-panel">
      <p>Seite uebersprungen (${gtPage.type || 'blank'}): ${escapeHtml(gtPage.notes || '')}</p>
    </div>`;
    return;
  }

  // Current transcription (from review or from draft)
  const currentText = existingReview ? existingReview.transcription : gtPage.transcription;
  const isApproved = existingReview?.approved || false;

  // Build variant panels
  const variantEntries = [
    { key: 'pro', label: 'C: Gemini Pro', text: variants.pro || '' },
    { key: 'flash', label: 'B: Gemini Flash', text: variants.flash || '' },
    { key: 'flash_lite', label: 'A: Flash Lite', text: variants.flash_lite || '' },
  ];

  let variantsHtml = '';
  for (const v of variantEntries) {
    const isSelected = v.text === currentText;
    variantsHtml += `
      <div class="gt-variant ${isSelected ? 'selected' : ''}" data-variant="${v.key}">
        <div class="gt-variant__header">
          <span>${v.label}</span>
          <span>${v.text.length} Z.</span>
        </div>
        <div class="gt-variant__text">${escapeHtml(v.text || '(leer)')}</div>
      </div>`;
  }

  const approveLabel = isApproved ? '&#10003; Approved' : 'Approve Page';
  const approveClass = isApproved ? 'gt-approve-btn approved' : 'gt-approve-btn';

  diffContent.innerHTML = `
    <div class="gt-review-panel">
      <div class="gt-review-panel__hint">
        Klick auf eine Variante um sie als GT zu uebernehmen:
      </div>
      ${variantsHtml}
      <button type="button" class="${approveClass}" id="gtApproveBtn">${approveLabel}</button>
    </div>`;

  // Click handlers for variant selection
  diffContent.querySelectorAll('.gt-variant').forEach(el => {
    el.addEventListener('click', () => {
      const varKey = el.dataset.variant;
      const varText = variants[varKey] || '';
      // Save selection
      state.gtReviews.set(reviewKey, {
        transcription: varText,
        source: varKey,
        approved: false,
      });
      saveGtReviewsToStorage();
      renderGtReview();
    });
  });

  // Approve button
  const approveBtn = document.getElementById('gtApproveBtn');
  if (approveBtn) {
    approveBtn.addEventListener('click', () => {
      const review = state.gtReviews.get(reviewKey) || {
        transcription: gtPage.transcription,
        source: source,
      };
      review.approved = !review.approved;
      state.gtReviews.set(reviewKey, review);
      saveGtReviewsToStorage();
      renderGtReview();
      showToast(review.approved ? `Seite ${pageIdx + 1} approved` : `Seite ${pageIdx + 1} unapproved`);
    });
  }
}

function downloadGtReview(objectId) {
  const gt = getGtDraft(objectId);
  if (!gt) return;

  const reviewedPages = [];
  for (let i = 0; i < (gt.pages || []).length; i++) {
    const key = `${objectId}:${i}`;
    const review = state.gtReviews.get(key);
    const gtPage = gt.pages[i];
    reviewedPages.push({
      page: i + 1,
      transcription: review ? review.transcription : gtPage.transcription,
      type: gtPage.type || 'content',
      source: review ? review.source : gtPage.source,
      approved: review ? review.approved : false,
      expert_edited: !!review,
    });
  }

  const allApproved = reviewedPages.filter(p => p.type === 'content').every(p => p.approved);

  const output = {
    object_id: gt.object_id,
    collection: gt.collection,
    group: gt.group,
    title: gt.title,
    models: gt.models,
    pages: reviewedPages,
    expert_verified: allApproved,
    reviewed_by: ensureReviewer() || 'Unbekannt',
    reviewed_at: new Date().toISOString(),
  };

  const blob = new Blob([JSON.stringify(output, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `${gt.object_id}_gt.json`;
  a.click();
  URL.revokeObjectURL(url);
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
  page_length_anomaly: 'Seitenl\u00e4ngen-Anomalie',
  page_image_mismatch: 'Bild-Text-Mismatch',
  language_mismatch: 'Sprach-Mismatch',
};
const REASON_KEYS = Object.keys(REASON_LABELS);
/* short forms for the chips in the catalog row (the cell is narrow) */
const REASON_SHORT_LABELS = {
  transcription_failed: 'Kein Text',
  transcription_partial: 'Unvollständig',
  page_length_anomaly: 'Seitenlänge',
  page_image_mismatch: 'Bild-Text',
  language_mismatch: 'Sprache',
};
const REASON_TOOLTIPS = {
  transcription_failed: 'Die Modellantwort war nicht auswertbar — das Objekt hat keinen Text und muss neu transkribiert werden',
  transcription_partial: 'Einzelne Scans kamen ohne Transkription zurück (Chunk-Fehler oder abgebrochene Modellantwort) — sie sind nicht leer, sondern ungelesen und müssen neu transkribiert werden',
  page_length_anomaly: 'Einzelne Seiten weichen stark von der mittleren Textlänge des Objekts ab — Hinweis auf Abbruch oder übersehenen Text (Precision 100%)',
  page_image_mismatch: 'Anzahl transkribierter Seiten weicht von der Anzahl Faksimile-Bilder ab (Precision 100%)',
  language_mismatch: 'Erkannte Sprache weicht von der TEI-Sprachangabe ab (Precision 50%)',
};

const CHART_FONT = "'Source Sans 3', sans-serif";
const CHART_COLORS = {
  burgundyAlpha: 'rgba(99, 26, 52, 0.7)',
  success: '#2d6a2d',
  successDark: '#1a6b1a',
  successMid: '#4a8f4a',
  warning: '#8a6914',
  warningOrange: '#c47a20',
  agentBlue: '#1e5a8a',
  danger: '#a0522d',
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
  const d = {
    total: 0,
    contentPages: 0,
    totalPages: 0,
    blankPages: 0,
    totalChars: 0,
    needsReview: 0,
    dwrHistogram: new Array(8).fill(0),
    dwrCount: 0,
    dwrSum: 0,
    reasonCounts: {},
    byGroup: {},
    groupReasonMatrix: {},
    // Coverage
    perCollection: {},
    pagesByCollection: {},
    // Review tiers
    gtVerifiedCount: 0,
    approvedCount: 0,
    unrecordedCount: 0,
    agentCount: 0,
    llmOkCount: 0,
    priorityCount: 0,
    // Confidence
    confDist: { high: 0, medium: 0, low: 0 },
    // Consensus
    consensusCount: 0,
    consCatDist: {},
    consensusCerBins: new Array(5).fill(0),
  };

  for (const o of state.catalog) {
    d.total++;
    d.contentPages += o.contentPages || 0;
    d.blankPages += o.blankPages || 0;
    d.totalPages += o.pageCount || 0;
    d.totalChars += (o.verification || {}).totalChars || 0;
    if (o.needsReview) d.needsReview++;

    // DWR histogram (8 bins: 0.0-0.1 ... 0.7+)
    if (o.dwrScore != null && o.dwrScore > 0) {
      d.dwrCount++;
      d.dwrSum += o.dwrScore;
      d.dwrHistogram[Math.min(7, Math.floor(o.dwrScore * 10))]++;
    }

    // Collection
    const col = o.collection;
    d.perCollection[col] = (d.perCollection[col] || 0) + 1;
    if (!d.pagesByCollection[col]) d.pagesByCollection[col] = { content: 0, blank: 0, other: 0 };
    d.pagesByCollection[col].content += o.contentPages || 0;
    d.pagesByCollection[col].blank += o.blankPages || 0;
    d.pagesByCollection[col].other += (o.pageCount || 0) - (o.contentPages || 0) - (o.blankPages || 0);

    // Review tiers
    if (isReviewerUnrecorded(o)) d.unrecordedCount++;
    else if (o.gtVerified || o.reviewStatus === 'gt_verified') d.gtVerifiedCount++;
    else if (o.reviewStatus === 'approved') d.approvedCount++;
    else if (o.reviewStatus === 'agent_verified') d.agentCount++;
    else if (o.needsReview) d.priorityCount++;
    else d.llmOkCount++;

    // Confidence
    const conf = o.confidence || '';
    if (conf === 'high') d.confDist.high++;
    else if (conf === 'medium') d.confDist.medium++;
    else if (conf === 'low') d.confDist.low++;

    // Consensus
    if (o.consensusCategory) {
      d.consensusCount++;
      d.consCatDist[o.consensusCategory] = (d.consCatDist[o.consensusCategory] || 0) + 1;
    }
    if (o.consensusCer != null) {
      const cer = o.consensusCer * 100;
      const bin = cer < 3 ? 0 : cer < 5 ? 1 : cer < 10 ? 2 : cer < 20 ? 3 : 4;
      d.consensusCerBins[bin]++;
    }

    // Group + reasons (single pass)
    const g = o.group || '?';
    if (!d.byGroup[g]) d.byGroup[g] = { count: 0, label: o.groupLabel || g };
    d.byGroup[g].count++;

    if (o.needsReviewReasons && o.needsReviewReasons.length > 0) {
      if (!d.groupReasonMatrix[g]) d.groupReasonMatrix[g] = {};
      for (const r of o.needsReviewReasons) {
        d.reasonCounts[r] = (d.reasonCounts[r] || 0) + 1;
        d.groupReasonMatrix[g][r] = (d.groupReasonMatrix[g][r] || 0) + 1;
      }
    }
  }
  return d;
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

function formatNum(n) { return n.toLocaleString('de'); }
function formatChars(n) {
  return n >= 1e6 ? (n / 1e6).toFixed(1).replace('.', ',') + '\u00a0Mio.' : formatNum(n);
}

function donutOptions(legendPos) {
  return {
    responsive: true,
    maintainAspectRatio: false,
    cutout: '55%',
    plugins: {
      legend: { display: true, position: legendPos || 'bottom', labels: { font: { family: CHART_FONT, size: 11 }, padding: 12, usePointStyle: true, pointStyle: 'circle' } },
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
  if (subtitle) subtitle.textContent = `Qualit\u00e4tsmetriken f\u00fcr ${d.total} transkribierte Objekte.`;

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

  grid.innerHTML = `
    <div class="stats-section">
      <div class="stats-section__header">
        <h2 class="stats-section__title">1. Verifikation</h2>
        <p class="stats-section__desc">Drei Status: Mensch-geprüft (gilt als verifiziert, Ground-Truth-fähig), Agent-geprüft, Ungeprüft. Eigens gezählt werden Freigaben, bei denen nicht festgehalten ist, wer geprüft hat. Qualitätssignale priorisieren die Sichtung.</p>
        <p class="stats-section__source">Quelle: <code>serve.py</code> (Review-API) + <code>quality_signals.py</code> \u2192 <code>catalog.json</code> (reviewStatus, needsReview)</p>
      </div>
      <div class="stats-section__grid">
        <div class="stats-card">
          <div class="stats-card__title">Review-Status</div>
          <div class="stats-card__subtitle">Verteilung der ${d.total} Objekte nach Verifikationsstufe.</div>
          <div class="stats-card__chart-wrap stats-card__chart-wrap--donut"><canvas id="chartReview"></canvas></div>
        </div>
        <div class="stats-card">
          <div class="stats-card__title">Review-Gr\u00fcnde</div>
          <div class="stats-card__subtitle">${signalTotal} Signale bei ${d.needsReview} Objekten. Precision: Seitenl\u00e4nge 100%, Bild-Text 100%, Sprache 50%.</div>
          <div class="stats-card__chart-wrap stats-card__chart-wrap--hbar"><canvas id="chartReasons"></canvas></div>
        </div>
      </div>
    </div>

    <div class="stats-section">
      <div class="stats-section__header">
        <h2 class="stats-section__title">2. Textcharakteristik</h2>
        <p class="stats-section__desc">Textdichte pro Inhaltsseite nach Dokumenttyp. Registerblaetter (Gruppe A, 73% der Handschrift) enthalten nur Stichwortnotizen; Zeitungsausschnitte sind textdicht.</p>
        <p class="stats-section__source">Quelle: <code>quality_signals.py</code> (chars_per_page) \u2192 <code>catalog.json</code> (verification.avgCharsPerPage)</p>
      </div>
      <div class="stats-section__grid">
        <div class="stats-card stats-card--wide">
          <div class="stats-card__title">Zeichen pro Inhaltsseite nach Dokumenttyp</div>
          <div class="stats-card__subtitle">Median der durchschnittlichen Zeichenzahl pro Inhaltsseite.</div>
          <div class="stats-card__chart-wrap stats-card__chart-wrap--hbar"><canvas id="chartCharsPerPage"></canvas></div>
        </div>
      </div>
    </div>

    <div class="stats-section">
      <div class="stats-section__header">
        <h2 class="stats-section__title">3. Signalanalyse</h2>
        <p class="stats-section__desc">Welche Dokumenttypen l\u00f6sen welche Quality Signals aus? Zeigt systematische Qualit\u00e4tsunterschiede.</p>
        <p class="stats-section__source">Quelle: <code>quality_signals.py</code> (needs_review_reasons) \u2192 <code>catalog.json</code> (needsReviewReasons)</p>
      </div>
      <div class="stats-section__grid">
        <div class="stats-card stats-card--wide">
          <div class="stats-card__title">Qualit\u00e4tssignale nach Dokumenttyp</div>
          <div class="stats-card__subtitle">Anteil Objekte pro Gruppe, die das jeweilige Signal ausl\u00f6sen (%).</div>
          <div id="heatmapContainer"></div>
        </div>
      </div>
    </div>
  `;

  if (typeof Chart === 'undefined') return;
  renderReviewDonut(d);
  renderReasonsChart(d);
  renderCharsPerPageChart(groupChars);
  renderHeatmap(d);
}

function renderReviewDonut(d) {
  const ctx = document.getElementById('chartReview');
  if (!ctx) return;
  const segments = [
    { label: 'Mensch-geprüft', value: d.gtVerifiedCount + d.approvedCount, color: CHART_COLORS.success },
    { label: REVIEWER_UNRECORDED_LABEL, value: d.unrecordedCount, color: CHART_COLORS.gold },
    { label: 'Agent-geprüft', value: d.agentCount, color: CHART_COLORS.agentBlue },
    { label: 'Ungeprüft, ohne Signal', value: d.llmOkCount, color: CHART_COLORS.muted },
    { label: 'Ungeprüft, zuerst sichten', value: d.priorityCount, color: CHART_COLORS.warningOrange },
  ].filter(s => s.value > 0);
  const opts = donutOptions('bottom');
  opts.onClick = (_, elems) => {
    if (elems.length > 0 && segments[elems[0].index].label === 'Ungeprüft, zuerst sichten') navigate('catalog?review_status=priority');
  };
  state.statsCharts.push(new Chart(ctx, {
    type: 'doughnut',
    data: { labels: segments.map(s => `${s.label} (${s.value})`), datasets: [{ data: segments.map(s => s.value), backgroundColor: segments.map(s => s.color) }] },
    options: opts,
  }));
}

function renderCharsPerPageChart(groupChars) {
  const ctx = document.getElementById('chartCharsPerPage');
  if (!ctx) return;
  const entries = Object.entries(groupChars)
    .filter(([, v]) => v.chars.length > 0)
    .map(([g, v]) => {
      const sorted = v.chars.slice().sort((a, b) => a - b);
      const median = sorted[Math.floor(sorted.length / 2)];
      return { group: g, median: Math.round(median), objects: v.objects, pages: v.pages };
    })
    .sort((a, b) => b.median - a.median);
  const opts = chartOptions({ indexAxis: 'y' });
  opts.scales.x.title = axisTitle('Zeichen / Inhaltsseite (Median)');
  opts.plugins.tooltip = {
    backgroundColor: '#2D2D2D', titleFont: { family: CHART_FONT }, bodyFont: { family: CHART_FONT },
    callbacks: { label: item => `${item.raw} Zeichen (${entries[item.dataIndex].objects} Objekte, ${entries[item.dataIndex].pages} Seiten)` },
  };
  state.statsCharts.push(new Chart(ctx, {
    type: 'bar',
    data: {
      labels: entries.map(e => e.group),
      datasets: [{ label: 'Zeichen/Seite', data: entries.map(e => e.median), backgroundColor: CHART_COLORS.burgundyAlpha }],
    },
    options: opts,
  }));
}

function renderReasonsChart(d) {
  const ctx = document.getElementById('chartReasons');
  if (!ctx) return;
  const entries = Object.entries(d.reasonCounts).sort((a, b) => b[1] - a[1]);
  if (entries.length === 0) return;
  const opts = chartOptions({ indexAxis: 'y' });
  opts.scales.x.title = axisTitle('Anzahl');
  // drill down into the clicked signal, not the whole triage list
  opts.onClick = (e, elems) => {
    const reason = elems.length > 0 ? entries[elems[0].index][0] : null;
    navigate(reason ? `catalog?reason=${encodeURIComponent(reason)}` : 'catalog?review_status=priority');
  };
  state.statsCharts.push(new Chart(ctx, {
    type: 'bar',
    data: {
      labels: entries.map(([r]) => REASON_LABELS[r] || r),
      datasets: [{ label: 'Signale', data: entries.map(([, n]) => n), backgroundColor: CHART_COLORS.burgundyAlpha }],
    },
    options: opts,
  }));
}

function renderHeatmap(d) {
  const container = document.getElementById('heatmapContainer');
  if (!container) return;
  const groups = Object.keys(d.byGroup).sort();
  if (groups.length === 0) { container.innerHTML = ''; return; }

  const headerCells = REASON_KEYS.map(r => `<th>${REASON_LABELS[r]}</th>`).join('');
  const rows = groups.map(g => {
    const total = d.byGroup[g].count;
    const matrix = d.groupReasonMatrix[g] || {};
    const cells = REASON_KEYS.map(r => {
      const count = matrix[r] || 0;
      if (count === 0) return '<td><span class="stats-heatmap__cell stats-heatmap__cell--zero">\u2014</span></td>';
      const pct = Math.round(count / total * 100);
      const alpha = Math.min(0.6, pct / 100 * 1.2);
      return `<td><a href="#catalog?reason=${encodeURIComponent(r)}" class="stats-heatmap__cell${alpha > 0.3 ? ' stats-heatmap__cell--bright' : ''}" style="background:rgba(99,26,52,${alpha.toFixed(2)})" data-tooltip="${count} von ${total} Objekten — ${escapeHtml(REASON_TOOLTIPS[r] || REASON_LABELS[r])}">${pct}%</a></td>`;
    }).join('');
    return `<tr><td><a href="#catalog?group=${g.toLowerCase()}" class="stats-heatmap__group">${g} \u2013 ${escapeHtml(d.byGroup[g].label)} (${total})</a></td>${cells}</tr>`;
  }).join('');

  container.innerHTML = `<div class="stats-heatmap-wrap"><table class="stats-heatmap"><thead><tr><th>Gruppe</th>${headerCells}</tr></thead><tbody>${rows}</tbody></table></div>`;
}

/* ===== Event Handlers ===== */

function initEvents() {
  // Stats toggle (event delegation — statsToggle is re-created on each renderStats)
  document.getElementById('catalogStats').addEventListener('click', e => {
    if (e.target.id === 'statsToggle' || e.target.closest('#statsToggle')) {
      const details = document.getElementById('statsDetails');
      const toggle = document.getElementById('statsToggle');
      if (!details || !toggle) return;
      const open = details.classList.toggle('open');
      toggle.innerHTML = open ? 'Weniger &#9652;' : 'Details &#9662;';
      toggle.setAttribute('aria-expanded', String(open));
    }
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

  // Table row click + keyboard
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
      return;
    }
    const row = e.target.closest('tr[data-id]');
    if (row) navigate('view/' + row.dataset.id);
  });
  catalogBody.addEventListener('keydown', e => {
    if (e.key === 'Enter' || e.key === ' ') {
      if (e.target.closest('.reason-chip')) return;  // the button handles itself
      const row = e.target.closest('tr[data-id]');
      if (row) { e.preventDefault(); navigate('view/' + row.dataset.id); }
    }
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
  document.getElementById('pageInfo').addEventListener('click', activatePageJumpInput);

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

  // Viewer: GT review
  document.getElementById('reviewGtBtn').addEventListener('click', toggleGtReview);

  // Viewer: approve object
  document.getElementById('approveBtn').addEventListener('click', () => {
    if (!state.isLocal || !state.currentObjectId) return;
    toggleObjectApproval(state.currentObjectId);
  });

  // Viewer: GT verify (highest tier — character-level verification against facsimile)
  document.getElementById('gtVerifyBtn').addEventListener('click', () => {
    if (!state.isLocal || !state.currentObjectId) return;
    gtVerifyObject(state.currentObjectId);
  });

  // Viewer: edit toggle
  document.getElementById('editBtn').addEventListener('click', () => {
    if (!state.isLocal) return;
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

  // Viewer: JSON download
  document.getElementById('saveBtn').addEventListener('click', () => {
    if (!state.isLocal || !state.currentObjectId) return;
    if (state.gtReviewMode) {
      downloadGtReview(state.currentObjectId);
      showToast('GT Review exportiert');
      return;
    }
    if (state.editMode) saveCurrentEdit();
    downloadJson(state.currentObjectId);
    showToast('JSON exportiert');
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

  // Touch swipe
  let touchStartX = 0;
  document.addEventListener('touchstart', e => { touchStartX = e.touches[0].clientX; }, { passive: true });
  document.addEventListener('touchend', e => {
    if (!document.body.classList.contains('view-viewer')) return;
    if (e.target.tagName === 'TEXTAREA') return;
    const diff = e.changedTouches[0].clientX - touchStartX;
    if (Math.abs(diff) > 60) changeViewerPage(diff < 0 ? 1 : -1);
  });

  // Hash change
  window.addEventListener('hashchange', route);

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
    history.replaceState(null, '', `#view/${state.currentObjectId}/${state.currentPage + 1}`);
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
    navigate('view/' + state.filteredObjects[next].id);
  }
}

/* ===== Init ===== */

async function init() {
  detectLocal();
  loadFitMode();
  applyFitMode();
  loadEditsFromStorage();
  loadGtReviewsFromStorage();
  loadApprovalsFromStorage();

  try {
    await loadCatalog();
  } catch {
    document.getElementById('catalog').innerHTML =
      '<div class="loading" style="animation:none">Fehler beim Laden des Katalogs.</div>';
    return;
  }

  // Load GT data in background
  loadGtData();

  state.hasReviewData = state.catalog.some(o => o.needsReview !== undefined);
  state.hasConsensusData = state.catalog.some(o => o.consensusCategory);
  initCatalogFilters();
  renderStats();
  applyFilters();
  initEvents();
  state.searchQuery = document.getElementById('searchInput').value.trim(); // typed while loading
  route();
  applyWorkspacePanel();
  initWorkspaceActions();
  initReviewer();
}

init();
