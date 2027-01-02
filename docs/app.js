// GitHub Trending v2 — Live JSON Client
// Loads ./trending.json (compatible with both legacy string fields and numeric v2 fields).
// Falls back cleanly to embedded SNAPSHOT_DATA when opened offline or via file://.
const DATA_URL = "./trending.json";

const STORAGE_KEYS = {
  theme: "gh-trending-v2-theme",
  saved: "gh-trending-v2-saved",
  view: "gh-trending-v2-view"
};

const LANGUAGE_COLORS = {
  Python: "#3572A5",
  TypeScript: "#3178c6",
  JavaScript: "#f1e05a",
  Shell: "#89e051",
  Go: "#00ADD8",
  Rust: "#dea584",
  "C++": "#f34b7d",
  C: "#8b949e",
  Dart: "#00B4AB",
  HTML: "#e34c26",
  CSS: "#563d7c",
  Java: "#b07219",
  Ruby: "#701516",
  PHP: "#4F5D95",
  Swift: "#F05138",
  Kotlin: "#A97BFF",
  Vue: "#41b883",
  Svelte: "#ff3e00"
};

const SECURITY_PATTERN = /\b(security|pentest|pentester|osint|exploit|vulnerabilit|honeypot|decepticon|prompt|red[\s-]?team|ctf|malware|cyber)\b/i;

const CURATED_SECURITY_RESOURCES = [
  {
    id: "iamniskey/chaptgpt-prompt-for-ethical-hacking",
    name: "IamNiskey/CHAPTGPT-PROMPT-FOR-ETHICAL-HACKING",
    url: "https://github.com/IamNiskey/CHAPTGPT-PROMPT-FOR-ETHICAL-HACKING",
    description: "A collection of prompts related to ethical hacking and cybersecurity.",
    language: null,
    languageColor: null,
    stars: null,
    forks: null,
    gain: null,
    periodLabel: null,
    topics: ["security", "prompts"],
    kind: "link"
  },
  {
    id: "github-topic-chatgpt-prompts",
    name: "GitHub: ChatGPT Prompts topic",
    url: "https://github.com/topics/chatgpt-prompts",
    description: "Explore public repositories tagged with the ChatGPT prompts topic.",
    language: null,
    languageColor: null,
    stars: null,
    forks: null,
    gain: null,
    periodLabel: null,
    topics: ["prompts", "topic-directory"],
    kind: "topic"
  },
  {
    id: "batlez/chatgpt-jailbreak-pro",
    name: "Batlez/ChatGPT-Jailbreak-Pro",
    url: "https://github.com/Batlez/ChatGPT-Jailbreak-Pro",
    description: "A public repository focused on jailbreak-style prompt examples. Review content and use responsibly.",
    language: null,
    languageColor: null,
    stars: null,
    forks: null,
    gain: null,
    periodLabel: null,
    topics: ["prompts", "security-research"],
    kind: "link"
  }
];

const SNAPSHOT_DATA = {
  updated_at: "2027-01-01 09:51 UTC",
  new_today: [],
  daily: [
    {
      repo: "0x0funky/agent-sprite-forge",
      url: "https://github.com/0x0funky/agent-sprite-forge",
      description: "Agent skills that turn a request into 2D game art: characters, moves, maps, and now whole games you can play in the browser.",
      language: "Python",
      stars: 16301,
      forks: 1323,
      period_stars: 1260,
      period_stars_text: "1,260 stars today",
      topics: ["ai-agents", "game-dev"]
    },
    {
      repo: "mattpocock/skills",
      url: "https://github.com/mattpocock/skills",
      description: "Skills for Real Engineers. Straight from my .agents directory.",
      language: "Shell",
      stars: 363958,
      forks: 30788,
      period_stars: 1489,
      period_stars_text: "1,489 stars today",
      topics: ["developer-tools", "ai-agents"]
    },
    {
      repo: "physicsdolphin/nv-uefi-unlocker",
      url: "https://github.com/physicsdolphin/nv-uefi-unlocker",
      description: "UEFI pre-driver NVIDIA GPU unlocker for Windows, Linux, and EFI-bootable systems written in Rust.",
      language: "Rust",
      stars: 8260,
      forks: 576,
      period_stars: 1774,
      period_stars_text: "1,774 stars today",
      topics: ["uefi", "gpu", "rust"]
    }
  ],
  weekly: [],
  monthly: [],
  ai: [],
  popularity: { most_starred: [] }
};

const TAB_TITLES = {
  daily: "Daily Trending",
  weekly: "Weekly Trending",
  monthly: "Monthly Trending",
  popularity: "Most Starred Repositories",
  ai: "AI & Developer Tools",
  security: "Security & Prompts",
  saved: "Saved Repositories"
};

const POPULARITY_TITLES = {
  most_starred: "Most Starred Repositories",
  most_forked: "Most Forked Repositories",
  rising_stars: "Rising Stars — 7 Days",
  rising_forks: "Rising Forks — 7 Days",
  new_projects: "New Projects — 30 Days"
};

const state = {
  raw: SNAPSHOT_DATA,
  data: null,
  newToday: new Set(),
  tab: "daily",
  popularityView: "most_starred",
  search: "",
  language: "all",
  sort: "gain",
  view: readStorage(STORAGE_KEYS.view, "grid"),
  saved: new Set(readSavedIds()),
  usingFallback: false
};

const els = {
  tabs: Array.from(document.querySelectorAll('[role="tab"]')),
  searchInput: document.getElementById("searchInput"),
  clearSearch: document.getElementById("clearSearch"),
  kbdHint: document.getElementById("kbdHint"),
  popularityViewWrap: document.getElementById("popularityViewWrap"),
  popularityView: document.getElementById("popularityView"),
  languageSelect: document.getElementById("languageSelect"),
  sortSelect: document.getElementById("sortSelect"),
  viewGrid: document.getElementById("viewGrid"),
  viewList: document.getElementById("viewList"),
  resultsTitle: document.getElementById("resultsTitle"),
  resultCount: document.getElementById("resultCount"),
  copyTopBtn: document.getElementById("copyTopBtn"),
  activeFilters: document.getElementById("activeFilters"),
  repoContainer: document.getElementById("repoContainer"),
  statShown: document.getElementById("statShown"),
  statSecondaryLabel: document.getElementById("statSecondaryLabel"),
  statMomentum: document.getElementById("statMomentum"),
  statTopLang: document.getElementById("statTopLang"),
  savedCount: document.getElementById("savedCount"),
  freshnessText: document.getElementById("freshnessText"),
  freshnessLabel: document.getElementById("freshnessLabel"),
  footerSourceNote: document.getElementById("footerSourceNote"),
  themeToggle: document.getElementById("themeToggle"),
  toast: document.getElementById("toast")
};

let toastTimer = null;

function readStorage(key, fallback) {
  try {
    return localStorage.getItem(key) || fallback;
  } catch {
    return fallback;
  }
}

function writeStorage(key, value) {
  try {
    localStorage.setItem(key, value);
  } catch {
    // Ignore storage errors (private browsing, etc.)
  }
}

function readSavedIds() {
  try {
    const raw = localStorage.getItem(STORAGE_KEYS.saved);
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function persistSaved() {
  writeStorage(STORAGE_KEYS.saved, JSON.stringify(Array.from(state.saved)));
}

function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function parseFlexibleInt(value) {
  if (value == null || value === "") return null;
  if (typeof value === "number" && Number.isFinite(value)) return Math.round(value);
  const cleaned = String(value).replace(/,/g, "").trim();
  const match = cleaned.match(/([\d.]+)\s*([kKmM]?)/);
  if (!match) return null;
  let num = parseFloat(match[1]);
  if (!Number.isFinite(num)) return null;
  const suffix = match[2].toLowerCase();
  if (suffix === "k") num *= 1000;
  else if (suffix === "m") num *= 1000000;
  return Math.round(num);
}

function parsePeriodLabel(rawText, defaultPeriodLabel) {
  if (!rawText) return defaultPeriodLabel || null;
  const text = String(rawText).toLowerCase();
  if (text.includes("today")) return "today";
  if (text.includes("week")) return "this week";
  if (text.includes("month")) return "this month";
  return defaultPeriodLabel || null;
}

function normalizeLanguage(lang) {
  if (!lang) return null;
  const trimmed = String(lang).trim();
  if (!trimmed) return null;
  const lower = trimmed.toLowerCase();
  if (lower === "not specified" || lower === "other" || lower === "unknown" || lower === "n/a") {
    return null;
  }
  return trimmed;
}

function normalizeItem(raw, defaultPeriodLabel = null) {
  if (!raw || typeof raw !== "object") return null;

  const fullName = String(raw.repo || raw.name || raw.id || "").trim();
  if (!fullName) return null;

  const isTopic = raw.kind === "topic" || String(raw.url || "").includes("/topics/");
  const id = String(raw.id || fullName).trim().toLowerCase();
  const language = normalizeLanguage(raw.language);
  const stars = parseFlexibleInt(raw.stars);
  const forks = parseFlexibleInt(raw.forks);

  // Supports both legacy `period_stars: "1,260 stars today"` and numeric `period_stars: 1260` + `period_stars_text`
  const periodText = raw.period_stars_text || (typeof raw.period_stars === "string" ? raw.period_stars : "");
  const gain = parseFlexibleInt(raw.gain ?? raw.period_stars);
  const periodLabel = gain != null && gain > 0 ? parsePeriodLabel(periodText, defaultPeriodLabel) : null;

  const topics = Array.isArray(raw.topics)
    ? raw.topics.map((t) => String(t).trim()).filter(Boolean)
    : [];

  const rawLicense = raw.license ? String(raw.license).trim() : "";
  const license = rawLicense && rawLicense.toUpperCase() !== "NOASSERTION" ? rawLicense : null;

  return {
    id,
    name: fullName,
    url: raw.url || `https://github.com/${fullName}`,
    description: String(raw.description || "No description provided.").trim(),
    language,
    languageColor: raw.language_color || raw.languageColor || null,
    license,
    stars: isTopic ? null : stars,
    forks: isTopic ? null : forks,
    gain: isTopic ? null : (gain && gain > 0 ? gain : null),
    periodLabel,
    topics,
    kind: isTopic ? "topic" : (raw.kind || "repo")
  };
}

function normalizeDataset(payload) {
  const daily = (payload.daily || []).map((r) => normalizeItem(r, "today")).filter(Boolean);
  const weekly = (payload.weekly || []).map((r) => normalizeItem(r, "this week")).filter(Boolean);
  const monthly = (payload.monthly || []).map((r) => normalizeItem(r, "this month")).filter(Boolean);

  // `ai` can be an array of repo objects (real repo) OR array of IDs (fallback)
  const dailyById = new Map(daily.map((r) => [r.id, r]));
  const ai = (payload.ai || [])
    .map((entry) => (typeof entry === "string" ? dailyById.get(entry.toLowerCase()) : normalizeItem(entry, "today")))
    .filter(Boolean);

  const popularityBuckets = {};
  for (const key of ["most_starred", "most_forked", "rising_stars", "rising_forks", "new_projects"]) {
    popularityBuckets[key] = (payload.popularity?.[key] || [])
      .map((r) => normalizeItem(r, null))
      .filter(Boolean);
  }
  const popularityAll = Object.values(popularityBuckets).flat();

  // Build topic map if popularity or any section carries topics (enables live topic chips across tabs)
  const topicMap = new Map();
  for (const list of [popularityAll, daily, weekly, monthly, ai]) {
    for (const item of list) {
      if (item.topics.length > 0 && !topicMap.has(item.id)) {
        topicMap.set(item.id, item.topics);
      }
    }
  }
  for (const list of [daily, weekly, monthly, ai, popularityAll]) {
    for (const item of list) {
      if (item.topics.length === 0 && topicMap.has(item.id)) {
        item.topics = topicMap.get(item.id);
      }
    }
  }

  // Merge any explicit `security` items from JSON with matching security/OSINT/prompt repos + curated directory
  const securityMap = new Map();
  for (const rawItem of payload.security || []) {
    const normalized = normalizeItem(rawItem, null);
    if (normalized) securityMap.set(normalized.id, normalized);
  }
  for (const item of [...daily, ...weekly, ...monthly]) {
    if (securityMap.has(item.id)) continue;
    const text = `${item.name} ${item.description} ${item.topics.join(" ")}`;
    if (SECURITY_PATTERN.test(text)) securityMap.set(item.id, item);
  }
  for (const curated of CURATED_SECURITY_RESOURCES) {
    if (!securityMap.has(curated.id)) securityMap.set(curated.id, curated);
  }

  const newToday = new Set(
    (payload.new_today || []).map((id) => String(id).trim().toLowerCase()).filter(Boolean)
  );

  return {
    updatedAt: payload.updated_at || payload.updatedAt || "",
    popularityUpdatedAt: payload.popularity_updated_at || "",
    newToday,
    daily,
    weekly,
    monthly,
    popularity: popularityBuckets,
    ai,
    security: Array.from(securityMap.values())
  };
}

function parseTimestamp(raw) {
  if (!raw) return null;
  let str = String(raw).trim();
  // Handle "2027-01-01 09:51 UTC" cleanly across Safari/Chromium/Firefox
  if (/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}(:\d{2})? UTC$/i.test(str)) {
    str = str.replace(" ", "T").replace(/ UTC$/i, "Z");
  }
  const date = new Date(str);
  return Number.isNaN(date.getTime()) ? null : date;
}

function formatNumber(n) {
  if (n == null || Number.isNaN(n)) return "";
  return new Intl.NumberFormat("en-US").format(n);
}

function formatCompact(n) {
  if (n == null || Number.isNaN(n)) return "—";
  if (n >= 1000000) return `${(n / 1000000).toFixed(1)}M`;
  if (n >= 10000) return `${(n / 1000).toFixed(1)}k`;
  return formatNumber(n);
}

function formatFreshness(raw) {
  const date = parseTimestamp(raw);
  if (!date) return { label: raw ? `Updated ${raw}` : "Updated recently", tooltip: raw || "" };

  const utcStr = date.toISOString().replace("T", " ").slice(0, 16) + " UTC";
  const diffHours = Math.round((Date.now() - date.getTime()) / 36e5);

  let label = `Updated ${utcStr}`;
  if (diffHours >= 0 && diffHours < 1) label = "Updated just now";
  else if (diffHours >= 1 && diffHours < 48) label = `Updated ${diffHours}h ago`;
  else if (diffHours >= 48 && diffHours < 24 * 30) label = `Updated ${Math.round(diffHours / 24)}d ago`;

  return { label, tooltip: utcStr };
}

function getAllUniqueItems() {
  const map = new Map();
  const buckets = [
    state.data.daily,
    state.data.weekly,
    state.data.monthly,
    ...Object.values(state.data.popularity || {}),
    state.data.ai,
    state.data.security
  ];
  for (const list of buckets) {
    for (const item of list || []) {
      if (!map.has(item.id)) map.set(item.id, item);
    }
  }
  return Array.from(map.values());
}

function getActiveDataset() {
  if (!state.data) return [];
  if (state.tab === "saved") {
    return getAllUniqueItems().filter((item) => state.saved.has(item.id));
  }
  if (state.tab === "popularity") {
    return state.data.popularity?.[state.popularityView] || [];
  }
  return state.data[state.tab] || [];
}

function populateLanguageSelect(dataset) {
  const counts = new Map();
  for (const item of dataset) {
    if (item.language) {
      counts.set(item.language, (counts.get(item.language) || 0) + 1);
    }
  }

  const sortedLangs = Array.from(counts.entries()).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));

  if (state.language !== "all" && !counts.has(state.language)) {
    state.language = "all";
  }

  const options = [`<option value="all">All languages (${dataset.length})</option>`];
  for (const [lang, count] of sortedLangs) {
    const selected = state.language === lang ? " selected" : "";
    options.push(`<option value="${escapeHtml(lang)}"${selected}>${escapeHtml(lang)} (${count})</option>`);
  }
  els.languageSelect.innerHTML = options.join("");
}

function filterAndSort(dataset) {
  const q = state.search.trim().toLowerCase();

  let items = dataset.filter((item) => {
    if (state.language !== "all" && item.language !== state.language) return false;
    if (!q) return true;
    const haystack = [
      item.name,
      item.description,
      item.language || "",
      ...(item.topics || [])
    ]
      .join(" ")
      .toLowerCase();
    return haystack.includes(q);
  });

  const effectiveSort = state.tab === "popularity" && state.sort === "gain" ? "stars" : state.sort;

  items = [...items].sort((a, b) => {
    if (effectiveSort === "gain") {
      return (b.gain ?? -1) - (a.gain ?? -1) || (b.stars ?? -1) - (a.stars ?? -1);
    }
    if (effectiveSort === "stars") {
      return (b.stars ?? -1) - (a.stars ?? -1);
    }
    if (effectiveSort === "forks") {
      return (b.forks ?? -1) - (a.forks ?? -1);
    }
    return a.name.localeCompare(b.name);
  });

  return items;
}

function updateStats(items) {
  els.statShown.textContent = formatNumber(items.length);

  const totalGain = items.reduce((sum, item) => sum + (item.gain || 0), 0);
  if (totalGain > 0 && state.tab !== "popularity") {
    els.statSecondaryLabel.textContent = "Stars gained";
    els.statMomentum.textContent = `+${formatCompact(totalGain)}`;
  } else {
    const totalStars = items.reduce((sum, item) => sum + (item.stars || 0), 0);
    els.statSecondaryLabel.textContent = "Total stars";
    els.statMomentum.textContent = totalStars > 0 ? formatCompact(totalStars) : "—";
  }

  const langCounts = new Map();
  for (const item of items) {
    if (item.language) {
      langCounts.set(item.language, (langCounts.get(item.language) || 0) + 1);
    }
  }
  if (langCounts.size === 0) {
    els.statTopLang.textContent = "—";
  } else {
    const [topLang, count] = Array.from(langCounts.entries()).sort((a, b) => b[1] - a[1])[0];
    els.statTopLang.textContent = `${topLang} (${count})`;
  }

  els.savedCount.textContent = String(state.saved.size);
}

function renderActiveFilters() {
  const chips = [];
  if (state.search.trim()) {
    chips.push(
      `<span class="filter-chip">Search: "${escapeHtml(state.search.trim())}" <button type="button" data-clear="search" aria-label="Remove search filter">×</button></span>`
    );
  }
  if (state.language !== "all") {
    chips.push(
      `<span class="filter-chip">Language: ${escapeHtml(state.language)} <button type="button" data-clear="language" aria-label="Remove language filter">×</button></span>`
    );
  }

  if (chips.length === 0) {
    els.activeFilters.hidden = true;
    els.activeFilters.innerHTML = "";
    return;
  }

  chips.push(`<button type="button" class="reset-link" data-clear="all">Clear all</button>`);
  els.activeFilters.innerHTML = chips.join("");
  els.activeFilters.hidden = false;
}

function splitRepoName(fullName, kind) {
  if (kind !== "repo" || !fullName.includes("/")) {
    return `<span class="repo-name-main">${escapeHtml(fullName)}</span>`;
  }
  const [owner, repo] = fullName.split("/");
  return `<span class="repo-owner">${escapeHtml(owner)}/</span>${escapeHtml(repo)}`;
}

function bookmarkIconSvg(isSaved) {
  const fill = isSaved ? "currentColor" : "none";
  return `<svg width="15" height="15" viewBox="0 0 24 24" fill="${fill}" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"></path></svg>`;
}

function renderCard(item, index) {
  const isSaved = state.saved.has(item.id);
  const isNew = state.newToday.has(item.id) && (state.tab === "daily" || state.tab === "ai");
  const langColor = item.languageColor || LANGUAGE_COLORS[item.language] || "#8b99ad";

  const langBadge = item.language
    ? `<span class="lang-badge"><span class="lang-dot" style="background:${langColor}" aria-hidden="true"></span>${escapeHtml(item.language)}</span>`
    : `<span class="type-badge">${item.kind === "topic" ? "Topic directory" : "Curated link"}</span>`;
  const licenseBadge = item.license
    ? `<span class="license-badge" title="License: ${escapeHtml(item.license)}">${escapeHtml(item.license)}</span>`
    : "";
  const footerLeft = `<div class="footer-left">${langBadge}${licenseBadge}</div>`;

  const metricParts = [];
  if (item.stars != null) {
    metricParts.push(
      `<span class="metric" title="${formatNumber(item.stars)} total stars"><svg width="13" height="13" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 .587l3.668 7.568 8.332 1.151-6.064 5.828 1.48 8.279L12 19.446l-7.417 3.967 1.481-8.279L0 9.306l8.332-1.151z"></path></svg>${formatCompact(item.stars)}</span>`
    );
  }
  if (item.forks != null) {
    metricParts.push(
      `<span class="metric" title="${formatNumber(item.forks)} forks"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="18" r="3"></circle><circle cx="6" cy="6" r="3"></circle><circle cx="18" cy="6" r="3"></circle><path d="M18 9v2c0 .6-.4 1-1 1H7c-.6 0-1-.4-1-1V9"></path><path d="M12 12v3"></path></svg>${formatCompact(item.forks)}</span>`
    );
  }
  if (item.gain != null && item.periodLabel && state.tab !== "popularity") {
    metricParts.push(
      `<span class="gain-pill" title="+${formatNumber(item.gain)} stars ${escapeHtml(item.periodLabel)}">+${formatNumber(item.gain)} ${escapeHtml(item.periodLabel)}</span>`
    );
  }

  const topicsHtml = (item.topics || [])
    .slice(0, 3)
    .map(
      (topic) =>
        `<button type="button" class="topic-pill" data-topic="${escapeHtml(topic)}" title="Filter by topic ${escapeHtml(topic)}">${escapeHtml(topic)}</button>`
    )
    .join("");

  const saveAria = isSaved ? `Remove ${item.name} from saved` : `Save ${item.name}`;

  return `
    <article class="repo-card">
      <div class="card-top">
        <div class="card-heading">
          <span class="rank">#${index + 1}</span>
          <h3>
            <a class="repo-link" href="${escapeHtml(item.url)}" target="_blank" rel="noopener noreferrer">
              ${splitRepoName(item.name, item.kind)}
            </a>
          </h3>
          ${isNew ? `<span class="new-badge" title="New on today's trending list">NEW</span>` : ""}
        </div>
        <button type="button" class="save-btn" data-save="${escapeHtml(item.id)}" aria-pressed="${isSaved}" aria-label="${escapeHtml(saveAria)}" title="${isSaved ? "Saved" : "Save"}">
          ${bookmarkIconSvg(isSaved)}
        </button>
      </div>

      <p class="repo-desc">${escapeHtml(item.description)}</p>

      ${topicsHtml ? `<div class="topic-row">${topicsHtml}</div>` : ""}

      <div class="card-footer">
        ${footerLeft}
        <div class="metrics">
          ${metricParts.join("")}
        </div>
      </div>

      <button type="button" class="save-btn list-save-btn" data-save="${escapeHtml(item.id)}" aria-pressed="${isSaved}" aria-label="${escapeHtml(saveAria)}" title="${isSaved ? "Saved" : "Save"}">
        ${bookmarkIconSvg(isSaved)}
      </button>
    </article>
  `;
}

function renderEmptyState() {
  if (state.tab === "saved" && state.saved.size === 0) {
    return `
      <div class="empty-state">
        <div class="empty-icon" aria-hidden="true">
          <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"></path></svg>
        </div>
        <h3>No saved repositories yet</h3>
        <p>Click the bookmark icon on any card to keep track of repositories you want to revisit.</p>
        <button type="button" class="btn-secondary" data-clear="to-daily">Browse Daily Trending</button>
      </div>
    `;
  }

  if (
    state.tab === "popularity" &&
    !state.search.trim() &&
    state.language === "all" &&
    (state.popularityView === "rising_stars" || state.popularityView === "rising_forks" || state.popularityView === "new_projects")
  ) {
    return `
      <div class="empty-state">
        <div class="empty-icon" aria-hidden="true">
          <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 7 13.5 15.5 8.5 10.5 2 17"></polyline><polyline points="16 7 22 7 22 13"></polyline></svg>
        </div>
        <h3>No entries yet for ${escapeHtml(POPULARITY_TITLES[state.popularityView])}</h3>
        <p>7-day growth rankings populate automatically once 7 daily snapshots are collected by GitHub Actions.</p>
        <button type="button" class="btn-secondary" data-clear="to-most-starred">View Most Starred</button>
      </div>
    `;
  }

  return `
    <div class="empty-state">
      <div class="empty-icon" aria-hidden="true">
        <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
      </div>
      <h3>No repositories match your filters</h3>
      <p>Try a broader keyword, switch languages, or reset your active filters.</p>
      <button type="button" class="btn-secondary" data-clear="all">Reset filters</button>
    </div>
  `;
}

function syncUrlParams() {
  try {
    const params = new URLSearchParams();
    if (state.tab !== "daily") params.set("tab", state.tab);
    if (state.tab === "popularity" && state.popularityView !== "most_starred") {
      params.set("pop", state.popularityView);
    }
    if (state.language !== "all") params.set("lang", state.language);
    if (state.sort !== "gain") params.set("sort", state.sort);
    if (state.search.trim()) params.set("q", state.search.trim());
    if (state.view !== "grid") params.set("view", state.view);

    const qs = params.toString();
    const nextUrl = qs ? `${window.location.pathname}?${qs}` : window.location.pathname;
    window.history.replaceState(null, "", nextUrl);
  } catch {
    // Ignore history API restrictions (e.g., file://)
  }
}

function applyUrlParams() {
  try {
    const params = new URLSearchParams(window.location.search);
    const validTabs = ["daily", "weekly", "monthly", "popularity", "ai", "security", "saved"];
    const validSorts = ["gain", "stars", "forks", "name"];
    const validPops = Object.keys(POPULARITY_TITLES);

    const tab = params.get("tab");
    if (tab && validTabs.includes(tab)) state.tab = tab;

    const pop = params.get("pop");
    if (pop && validPops.includes(pop)) {
      state.popularityView = pop;
      if (els.popularityView) els.popularityView.value = pop;
    }

    const lang = params.get("lang");
    if (lang) state.language = lang;

    const sort = params.get("sort");
    if (sort && validSorts.includes(sort)) {
      state.sort = sort;
      if (els.sortSelect) els.sortSelect.value = sort;
    }

    const q = params.get("q");
    if (q) {
      state.search = q;
      if (els.searchInput) els.searchInput.value = q;
    }

    const view = params.get("view");
    if (view === "grid" || view === "list") state.view = view;
  } catch {
    // Ignore invalid URLs
  }
}

function render() {
  const dataset = getActiveDataset();
  populateLanguageSelect(dataset);
  const items = filterAndSort(dataset);
  syncUrlParams();

  if (els.popularityViewWrap) {
    els.popularityViewWrap.hidden = state.tab !== "popularity";
  }

  els.resultsTitle.textContent =
    state.tab === "popularity"
      ? (POPULARITY_TITLES[state.popularityView] || TAB_TITLES.popularity)
      : (TAB_TITLES[state.tab] || "Trending Repositories");
  els.resultCount.textContent = `${items.length} ${items.length === 1 ? "item" : "items"}`;

  els.repoContainer.className = state.view === "list" ? "repo-list" : "repo-grid";
  els.viewGrid.setAttribute("aria-pressed", String(state.view === "grid"));
  els.viewList.setAttribute("aria-pressed", String(state.view === "list"));

  const hasSearch = state.search.length > 0;
  els.clearSearch.hidden = !hasSearch;
  els.kbdHint.hidden = hasSearch;

  els.tabs.forEach((tabBtn) => {
    const active = tabBtn.dataset.tab === state.tab;
    tabBtn.setAttribute("aria-selected", String(active));
    tabBtn.tabIndex = active ? 0 : -1;
  });

  renderActiveFilters();
  updateStats(items);

  els.repoContainer.innerHTML = items.length > 0
    ? items.map((item, idx) => renderCard(item, idx)).join("")
    : renderEmptyState();
}

function showToast(message) {
  els.toast.textContent = message;
  els.toast.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    els.toast.hidden = true;
  }, 2200);
}

function applyTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
  const nextLabel = theme === "dark" ? "Switch to light theme" : "Switch to dark theme";
  els.themeToggle.setAttribute("aria-label", nextLabel);
  writeStorage(STORAGE_KEYS.theme, theme);
}

function switchTab(nextTab) {
  if (!nextTab || nextTab === state.tab) return;
  state.tab = nextTab;
  // Default sort adjusts intuitively when entering Popularity
  if (nextTab === "popularity" && state.sort === "gain") {
    els.sortSelect.value = "stars";
  } else if (nextTab !== "popularity" && state.sort === "gain") {
    els.sortSelect.value = "gain";
  }
  render();
}

function bindEvents() {
  els.tabs.forEach((btn, index) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    btn.addEventListener("keydown", (event) => {
      if (event.key !== "ArrowRight" && event.key !== "ArrowLeft") return;
      event.preventDefault();
      const dir = event.key === "ArrowRight" ? 1 : -1;
      const target = els.tabs[(index + dir + els.tabs.length) % els.tabs.length];
      target.focus();
      switchTab(target.dataset.tab);
    });
  });

  els.searchInput.addEventListener("input", (event) => {
    state.search = event.target.value;
    render();
  });

  els.clearSearch.addEventListener("click", () => {
    state.search = "";
    els.searchInput.value = "";
    els.searchInput.focus();
    render();
  });

  els.languageSelect.addEventListener("change", (event) => {
    state.language = event.target.value;
    render();
  });

  els.sortSelect.addEventListener("change", (event) => {
    state.sort = event.target.value;
    render();
  });

  if (els.popularityView) {
    els.popularityView.addEventListener("change", (event) => {
      state.popularityView = event.target.value;
      if (state.popularityView === "most_forked" || state.popularityView === "rising_forks") {
        state.sort = "forks";
        els.sortSelect.value = "forks";
      } else {
        state.sort = "stars";
        els.sortSelect.value = "stars";
      }
      render();
    });
  }

  els.viewGrid.addEventListener("click", () => {
    state.view = "grid";
    writeStorage(STORAGE_KEYS.view, "grid");
    render();
  });

  els.viewList.addEventListener("click", () => {
    state.view = "list";
    writeStorage(STORAGE_KEYS.view, "list");
    render();
  });

  els.themeToggle.addEventListener("click", () => {
    const current = document.documentElement.getAttribute("data-theme") || "dark";
    applyTheme(current === "dark" ? "light" : "dark");
  });

  if (els.copyTopBtn) {
    els.copyTopBtn.addEventListener("click", async () => {
      const items = filterAndSort(getActiveDataset()).slice(0, 5);
      if (items.length === 0) {
        showToast("Nothing to copy yet");
        return;
      }
      const title = els.resultsTitle.textContent || "GitHub Trending";
      const lines = items.map((item, idx) => {
        const gainPart = item.gain != null && item.periodLabel ? ` (+${formatNumber(item.gain)} ${item.periodLabel})` : "";
        const starPart = item.stars != null ? ` · ${formatCompact(item.stars)}★` : "";
        return `${idx + 1}. ${item.name}${starPart}${gainPart} — ${item.url}`;
      });
      const text = `🚀 Top ${items.length} — ${title}\n\n${lines.join("\n")}\n\nExplore more: ${window.location.href}`;
      try {
        await navigator.clipboard.writeText(text);
        showToast(`Copied Top ${items.length} to clipboard`);
      } catch {
        showToast("Could not copy to clipboard");
      }
    });
  }

  document.addEventListener("click", (event) => {
    const saveBtn = event.target.closest("[data-save]");
    if (saveBtn) {
      const id = saveBtn.dataset.save;
      if (state.saved.has(id)) {
        state.saved.delete(id);
        showToast("Removed from saved");
      } else {
        state.saved.add(id);
        showToast("Saved repository");
      }
      persistSaved();
      render();
      return;
    }

    const topicBtn = event.target.closest("[data-topic]");
    if (topicBtn) {
      state.search = topicBtn.dataset.topic;
      els.searchInput.value = state.search;
      render();
      return;
    }

    const clearBtn = event.target.closest("[data-clear]");
    if (clearBtn) {
      const mode = clearBtn.dataset.clear;
      if (mode === "search") {
        state.search = "";
        els.searchInput.value = "";
      } else if (mode === "language") {
        state.language = "all";
      } else if (mode === "to-daily") {
        state.tab = "daily";
      } else if (mode === "to-most-starred") {
        state.popularityView = "most_starred";
        if (els.popularityView) els.popularityView.value = "most_starred";
      } else {
        state.search = "";
        state.language = "all";
        els.searchInput.value = "";
      }
      render();
    }
  });

  // Global keyboard shortcuts: '/' focuses search cleanly, 'Escape' clears search
  let suppressNextSlash = false;
  els.searchInput.addEventListener("beforeinput", (event) => {
    if (suppressNextSlash && event.data === "/") {
      event.preventDefault();
    }
    suppressNextSlash = false;
  });

  document.addEventListener("keydown", (event) => {
    const tag = document.activeElement?.tagName;
    if (
      event.key === "/" &&
      !event.ctrlKey &&
      !event.metaKey &&
      !event.altKey &&
      tag !== "INPUT" &&
      tag !== "TEXTAREA" &&
      tag !== "SELECT"
    ) {
      event.preventDefault();
      suppressNextSlash = true;
      setTimeout(() => {
        suppressNextSlash = false;
      }, 60);
      els.searchInput.focus();
    } else if (event.key === "Escape" && document.activeElement === els.searchInput && state.search) {
      state.search = "";
      els.searchInput.value = "";
      render();
    }
  });
}

async function loadData() {
  if (!DATA_URL) {
    state.usingFallback = true;
    return SNAPSHOT_DATA;
  }
  try {
    const response = await fetch(DATA_URL, { cache: "no-store" });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const json = await response.json();
    state.usingFallback = false;
    return json;
  } catch (err) {
    console.warn("Unable to load trending.json; falling back to embedded snapshot:", err);
    state.usingFallback = true;
    return SNAPSHOT_DATA;
  }
}

async function init() {
  applyTheme(readStorage(STORAGE_KEYS.theme, "dark"));

  const payload = await loadData();
  state.data = normalizeDataset(payload);
  state.newToday = state.data.newToday;

  const freshness = formatFreshness(state.data.updatedAt);
  els.freshnessLabel.textContent = state.usingFallback ? `${freshness.label} (offline snapshot)` : freshness.label;
  els.freshnessText.title = freshness.tooltip;

  if (state.usingFallback && els.footerSourceNote) {
    els.footerSourceNote.innerHTML =
      'Showing offline fallback snapshot · Serve with <code>trending.json</code> for live data.';
  }

  applyUrlParams();
  bindEvents();
  render();
}

init();
