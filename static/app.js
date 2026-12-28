(() => {
  const RASHIS = [
    ["Aries", "Mesha", "Mars"],
    ["Taurus", "Vrishabha", "Venus"],
    ["Gemini", "Mithuna", "Mercury"],
    ["Cancer", "Karka", "Moon"],
    ["Leo", "Simha", "Sun"],
    ["Virgo", "Kanya", "Mercury"],
    ["Libra", "Tula", "Venus"],
    ["Scorpio", "Vrishchika", "Mars"],
    ["Sagittarius", "Dhanu", "Jupiter"],
    ["Capricorn", "Makara", "Saturn"],
    ["Aquarius", "Kumbha", "Saturn"],
    ["Pisces", "Meena", "Jupiter"],
  ];

  const PLANET_SHORT = {
    Ascendant: "Asc",
    Sun: "Su",
    Moon: "Mo",
    Mars: "Ma",
    Mercury: "Me",
    Jupiter: "Ju",
    Venus: "Ve",
    Saturn: "Sa",
    Rahu: "Ra",
    Ketu: "Ke",
  };

  // Authentic North Indian Diamond geometry (400x400), anti-clockwise houses 1..12.
  const HOUSE_GEOMETRY = [
    { house: 1, points: "200,0 300,100 200,200 100,100", numPos: [200, 174], center: [200, 96] },
    { house: 2, points: "0,0 200,0 100,100", numPos: [100, 82], center: [100, 38] },
    { house: 3, points: "0,0 100,100 0,200", numPos: [82, 105], center: [38, 104] },
    { house: 4, points: "0,200 100,100 200,200 100,300", numPos: [172, 205], center: [92, 202] },
    { house: 5, points: "0,200 100,300 0,400", numPos: [82, 305], center: [38, 304] },
    { house: 6, points: "0,400 100,300 200,400", numPos: [100, 328], center: [100, 366] },
    { house: 7, points: "100,300 200,200 300,300 200,400", numPos: [200, 236], center: [200, 308] },
    { house: 8, points: "200,400 300,300 400,400", numPos: [300, 328], center: [300, 366] },
    { house: 9, points: "400,200 400,400 300,300", numPos: [318, 305], center: [362, 304] },
    { house: 10, points: "200,200 300,100 400,200 300,300", numPos: [228, 205], center: [308, 202] },
    { house: 11, points: "400,0 400,200 300,100", numPos: [318, 105], center: [362, 104] },
    { house: 12, points: "200,0 400,0 300,100", numPos: [300, 82], center: [300, 38] },
  ];

  const PREDICTION_SECTIONS = [
    "Health",
    "Emotion",
    "Luck",
    "Profession",
    "Personal Life",
    "Travel",
  ];

  const STORAGE_KEY = "jyotish_saved_kundlis_v1";
  const SIDEBAR_PREF_KEY = "jyotish_sidebar_collapsed";
  const SVG_NS = "http://www.w3.org/2000/svg";

  let savedKundlis = loadSavedKundlis();
  let activeRecordId = null;
  let currentData = null;
  let currentPredictionText = "";
  let selectedHouse = 1;
  let chartMode = "lagna"; // lagna | moon
  let expandedMahadasha = null;
  let renamingId = null;
  let selectedPalmFile = null;

  const $ = (id) => document.getElementById(id);

  // ---------------------------------------------------------------------------
  // Utilities
  // ---------------------------------------------------------------------------
  function escapeHtml(text) {
    return String(text ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function renderSimpleMarkdown(text) {
    return escapeHtml(text).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  }

  function createSvgEl(tag, attrs = {}) {
    const el = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) {
      el.setAttribute(k, String(v));
    }
    return el;
  }

  function formatDisplayDate(iso) {
    if (!iso || !iso.includes("-")) return iso || "";
    const [y, m, d] = iso.split("-");
    return `${d}/${m}/${y}`;
  }

  async function fetchWithTimeout(url, options, timeoutMs) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    try {
      return await fetch(url, { ...options, signal: controller.signal });
    } finally {
      clearTimeout(timer);
    }
  }

  function makeId() {
    return `k_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`;
  }

  // ---------------------------------------------------------------------------
  // Local Storage Sidebar Persistence (Chat-style Saved Kundlis)
  // ---------------------------------------------------------------------------
  function loadSavedKundlis() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      const parsed = raw ? JSON.parse(raw) : [];
      return Array.isArray(parsed) ? parsed : [];
    } catch {
      return [];
    }
  }

  function persistSavedKundlis() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(savedKundlis));
    } catch {
      // Ignore quota errors silently
    }
  }

  function upsertSavedKundli(planetaryData, aiText = "", existingId = null) {
    const now = Date.now();
    if (existingId) {
      const idx = savedKundlis.findIndex((item) => item.id === existingId);
      if (idx !== -1) {
        savedKundlis[idx] = {
          ...savedKundlis[idx],
          planetary_data: planetaryData,
          prediction: aiText || savedKundlis[idx].prediction || "",
          updatedAt: now,
        };
        persistSavedKundlis();
        renderSidebar();
        return existingId;
      }
    }

    const record = {
      id: makeId(),
      title: planetaryData.name || "Untitled Kundli",
      pinned: false,
      createdAt: now,
      updatedAt: now,
      planetary_data: planetaryData,
      prediction: aiText || "",
    };
    savedKundlis.unshift(record);
    activeRecordId = record.id;
    persistSavedKundlis();
    renderSidebar();
    return record.id;
  }

  function renderSidebar() {
    const listEl = $("sidebar-list");
    const query = ($("sidebar-search").value || "").trim().toLowerCase();

    const filtered = savedKundlis.filter((item) => {
      if (!query) return true;
      const d = item.planetary_data || {};
      const hay = [
        item.title,
        d.name,
        d.location && d.location.city,
        d.summary && d.summary.lagna,
        d.summary && d.summary.chandra_rashi,
        d.birth_details && d.birth_details.dob,
      ]
        .join(" ")
        .toLowerCase();
      return hay.includes(query);
    });

    const pinned = filtered.filter((x) => x.pinned).sort((a, b) => b.updatedAt - a.updatedAt);
    const recent = filtered.filter((x) => !x.pinned).sort((a, b) => b.updatedAt - a.updatedAt);

    if (filtered.length === 0) {
      listEl.innerHTML = `<p class="muted-xs" style="padding:12px 6px; text-align:center;">${
        query ? "No matching Kundlis found." : "No saved Kundlis yet. Generate one to save it here."
      }</p>`;
      return;
    }

    const renderGroup = (label, items) => {
      if (!items.length) return "";
      return `
        <div class="sidebar-group-label">${label}</div>
        ${items
          .map((item) => {
            const d = item.planetary_data || {};
            const isActive = item.id === activeRecordId;
            const meta = `${formatDisplayDate(d.birth_details && d.birth_details.dob)} · ${
              (d.location && d.location.city) || ""
            }`;
            if (renamingId === item.id) {
              return `
                <div class="saved-item${isActive ? " is-active" : ""}" data-id="${escapeHtml(item.id)}">
                  <input class="rename-input" type="text" value="${escapeHtml(item.title)}" data-rename-input="${escapeHtml(item.id)}" />
                </div>`;
            }
            return `
              <div class="saved-item${isActive ? " is-active" : ""}" data-select-id="${escapeHtml(item.id)}">
                <div class="saved-item-top">
                  <span class="saved-item-name" title="${escapeHtml(item.title)}">${item.pinned ? "📌 " : ""}${escapeHtml(item.title)}</span>
                  <div class="saved-item-actions">
                    <button type="button" class="mini-action-btn${item.pinned ? " is-pinned" : ""}" data-pin-id="${escapeHtml(item.id)}" title="${item.pinned ? "Unpin" : "Pin"}">${item.pinned ? "Unpin" : "Pin"}</button>
                    <button type="button" class="mini-action-btn" data-rename-id="${escapeHtml(item.id)}" title="Rename">Rename</button>
                    <button type="button" class="mini-action-btn is-danger" data-delete-id="${escapeHtml(item.id)}" title="Delete">Del</button>
                  </div>
                </div>
                <span class="saved-item-meta">${escapeHtml(meta)}</span>
              </div>`;
          })
          .join("")}
      `;
    };

    listEl.innerHTML = renderGroup("Pinned", pinned) + renderGroup("Recent", recent);

    // Wire events
    listEl.querySelectorAll("[data-select-id]").forEach((el) => {
      el.addEventListener("click", (ev) => {
        if (ev.target.closest("button")) return;
        const id = el.getAttribute("data-select-id");
        loadSavedRecordIntoView(id);
      });
    });

    listEl.querySelectorAll("[data-pin-id]").forEach((btn) => {
      btn.addEventListener("click", (ev) => {
        ev.stopPropagation();
        const id = btn.getAttribute("data-pin-id");
        const rec = savedKundlis.find((x) => x.id === id);
        if (rec) {
          rec.pinned = !rec.pinned;
          persistSavedKundlis();
          renderSidebar();
        }
      });
    });

    listEl.querySelectorAll("[data-rename-id]").forEach((btn) => {
      btn.addEventListener("click", (ev) => {
        ev.stopPropagation();
        renamingId = btn.getAttribute("data-rename-id");
        renderSidebar();
        const input = listEl.querySelector(`[data-rename-input="${renamingId}"]`);
        if (input) {
          input.focus();
          input.select();
        }
      });
    });

    listEl.querySelectorAll("[data-rename-input]").forEach((input) => {
      const commitRename = () => {
        const id = input.getAttribute("data-rename-input");
        const newName = input.value.trim();
        const rec = savedKundlis.find((x) => x.id === id);
        if (rec && newName) {
          rec.title = newName;
          if (rec.planetary_data) rec.planetary_data.name = newName;
          rec.updatedAt = Date.now();
          persistSavedKundlis();
          if (activeRecordId === id && currentData) {
            currentData.name = newName;
            $("report-title").textContent = `${newName} · Kundli Report`;
          }
        }
        renamingId = null;
        renderSidebar();
      };
      input.addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
          e.preventDefault();
          commitRename();
        } else if (e.key === "Escape") {
          renamingId = null;
          renderSidebar();
        }
      });
      input.addEventListener("blur", commitRename);
    });

    listEl.querySelectorAll("[data-delete-id]").forEach((btn) => {
      btn.addEventListener("click", (ev) => {
        ev.stopPropagation();
        const id = btn.getAttribute("data-delete-id");
        const rec = savedKundlis.find((x) => x.id === id);
        if (!rec) return;
        if (!window.confirm(`Delete saved Kundli "${rec.title}"?`)) return;
        savedKundlis = savedKundlis.filter((x) => x.id !== id);
        persistSavedKundlis();
        if (activeRecordId === id) {
          activeRecordId = savedKundlis[0] ? savedKundlis[0].id : null;
          if (activeRecordId) {
            loadSavedRecordIntoView(activeRecordId);
          }
        }
        renderSidebar();
      });
    });
  }

  function loadSavedRecordIntoView(id) {
    const rec = savedKundlis.find((x) => x.id === id);
    if (!rec || !rec.planetary_data) return;
    activeRecordId = id;
    currentPredictionText = rec.prediction || "";

    const d = rec.planetary_data;
    $("input-name").value = d.name || rec.title || "";
    if (d.birth_details) {
      $("input-dob").value = d.birth_details.dob || "";
      $("input-time").value = (d.birth_details.time || "").slice(0, 5);
    }
    if (d.location) {
      $("input-city").value = d.location.city || "";
      $("input-country").value = d.location.country || "India";
    }
    $("input-gender").value = d.gender || "";

    switchTab("kundli");
    renderFullReport(d);
    if (currentPredictionText) {
      $("kundli-ai-badge").textContent = "Saved";
      renderPredictionsFromText(currentPredictionText);
    } else {
      $("kundli-ai-badge").textContent = "Not generated";
      renderDefaultPredictions(d);
    }
    renderSidebar();
    closeSidebarOnMobile();
  }

  // Sidebar collapse / mobile drawer
  function isMobileViewport() {
    return window.matchMedia("(max-width: 780px)").matches;
  }

  function setSidebarCollapsed(collapsed) {
    const frame = $("app-frame");
    const backdrop = $("sidebar-backdrop");
    frame.classList.toggle("sidebar-collapsed", collapsed);
    $("sidebar-toggle-btn").setAttribute("aria-expanded", String(!collapsed));
    backdrop.hidden = collapsed || !isMobileViewport();
    if (!isMobileViewport()) {
      try {
        localStorage.setItem(SIDEBAR_PREF_KEY, collapsed ? "1" : "0");
      } catch {
        // ignore
      }
    }
  }

  function closeSidebarOnMobile() {
    if (isMobileViewport()) {
      setSidebarCollapsed(true);
    }
  }

  $("sidebar-toggle-btn").addEventListener("click", () => {
    const isCollapsed = $("app-frame").classList.contains("sidebar-collapsed");
    setSidebarCollapsed(!isCollapsed);
  });
  $("sidebar-close-btn").addEventListener("click", () => setSidebarCollapsed(true));
  $("sidebar-backdrop").addEventListener("click", () => setSidebarCollapsed(true));
  $("sidebar-search").addEventListener("input", renderSidebar);

  $("new-kundli-btn").addEventListener("click", () => {
    activeRecordId = null;
    $("input-name").value = "";
    $("input-dob").value = "";
    $("input-time").value = "";
    $("input-city").value = "";
    $("input-country").value = "India";
    $("input-gender").value = "";
    $("input-lat").value = "";
    $("input-lon").value = "";
    $("input-tz").value = "";
    $("kundli-feedback").textContent = "Enter birth details to generate a new Kundli.";
    switchTab("kundli");
    renderSidebar();
    closeSidebarOnMobile();
    $("input-name").focus();
  });

  // Initialize sidebar default state
  if (isMobileViewport()) {
    setSidebarCollapsed(true);
  } else {
    const savedPref = localStorage.getItem(SIDEBAR_PREF_KEY);
    setSidebarCollapsed(savedPref === "1");
  }

  // ---------------------------------------------------------------------------
  // Renderers for 7 Report Sections
  // ---------------------------------------------------------------------------
  function renderSummaryStrip(data) {
    const strip = $("summary-strip");
    const items = [
      ["Lagna", data.summary.lagna],
      ["Chandra Rashi", data.summary.chandra_rashi],
      ["Nakshatra", data.summary.janma_nakshatra],
      ["Surya Rashi", data.summary.surya_rashi],
    ];
    strip.innerHTML = items
      .map(
        ([label, val]) =>
          `<div class="summary-item"><span class="summary-label">${label}</span><span class="summary-value">${escapeHtml(val)}</span></div>`
      )
      .join("");
  }

  function renderKvRows(entries) {
    return entries
      .map(
        ([k, v]) =>
          `<div class="kv-row"><dt>${escapeHtml(k)}</dt><dd>${escapeHtml(v || "—")}</dd></div>`
      )
      .join("");
  }

  function renderBasicDetails(data) {
    const bd = data.birth_details || {};
    const loc = data.location || {};
    const p = data.panchang || {};
    const num = data.numerology || {};

    $("basic-profile-list").innerHTML = renderKvRows([
      ["Name", data.name || "Native"],
      ["Birth Date & Time", `${formatDisplayDate(bd.dob)} | ${(bd.time || "").slice(0, 5)}`],
      ["Birth Place", `${loc.city || ""}, ${loc.country || ""}`],
      ["Gender", data.gender || "Not specified"],
      ["Ascendant (Lagna)", data.summary.lagna],
      ["Moon Sign (Rashi)", data.summary.chandra_rashi],
      ["Nakshatra & Charan", `${p.nakshatra || data.planets.Moon.nakshatra} (Pada ${p.charan || data.planets.Moon.pada})`],
      ["Ayanamsa", `Lahiri ${Number(data.ayanamsa.value_degrees).toFixed(4)}°`],
    ]);

    $("numerology-list").innerHTML = renderKvRows([
      ["Radical Number (Moolank)", num.radical_number],
      ["Destiny Number (Bhagyank)", num.destiny_number],
      ["Name Number", num.name_number],
      ["Radical Ruler", num.radical_ruler],
      ["Friendly / Neutral / Evil", `${num.friendly_number || "—"} | ${num.neutral_number || "—"} | ${num.evil_number || "—"}`],
      ["Lucky Day", num.lucky_day],
      ["Lucky Color", num.lucky_color],
      ["Lucky God", num.lucky_god],
      ["Lucky Stone", num.lucky_stone],
      ["Lucky Substone", num.lucky_substone],
      ["Lucky Metal", num.lucky_metal],
      ["Lucky Mantra", num.lucky_mantra],
    ]);

    const panchangItems = [
      ["Tithi", p.tithi],
      ["Yog", p.yog],
      ["Karan", p.karan],
      ["Nakshatra Lord", p.nakshatra_lord],
      ["Sign Lord", p.sign_lord],
      ["Name Alphabet", p.name_alphabet],
      ["Tatva", p.tatva],
      ["Paya", p.paya],
      ["Varna", p.varna],
      ["Gan", p.gan],
      ["Nadi", p.nadi],
      ["Yoni", p.yoni],
      ["Vashya", p.vashya],
      ["Yunja", p.yunja],
      ["Charan", p.charan],
    ];
    $("panchang-list").innerHTML = panchangItems
      .map(
        ([k, v]) =>
          `<div class="kv-cell"><dt>${escapeHtml(k)}</dt><dd>${escapeHtml(v ?? "—")}</dd></div>`
      )
      .join("");
  }

  function renderDefaultPredictions(data) {
    const cardsEl = $("predictions-cards");
    $("predictions-raw-wrap").hidden = true;
    if (!data) {
      cardsEl.innerHTML = `<div class="pred-card"><h4>Ready</h4><p>Generate a Kundli report to view concise Hinglish predictions across Health, Emotion, Luck, Profession, Personal Life, and Travel.</p></div>`;
      return;
    }
    const items = [
      ["Health", `Lagna ${data.summary.lagna} ke hisaab se regular sleep aur hydration energy high rakhenge.`],
      ["Emotion", `Chandra Rashi ${data.summary.chandra_rashi} (${data.summary.janma_nakshatra}) se mindset steady aur intuitive rehta hai.`],
      ["Luck", `Current Dasha (${(data.dasha && data.dasha.current.mahadasha.planet) || "—"}) aur planetary yogas patience se opportunities denge.`],
      ["Profession", `House 10 aur Mercury/Saturn placement consistent skill-building aur planning se growth dete hain.`],
      ["Personal Life", `Clear aur warm communication se family aur close relationships mein harmony bani rahegi.`],
      ["Travel", `Short/long trips se pehle proper planning aur timing check karna beneficial rahega.`],
    ];
    cardsEl.innerHTML = items
      .map(([title, text]) => `<div class="pred-card"><h4>${escapeHtml(title)}</h4><p>${escapeHtml(text)}</p></div>`)
      .join("");
  }

  function parsePredictionSections(rawText) {
    const result = {};
    const regex = /\*\*\s*(Health|Emotion|Luck|Profession|Personal Life|Travel)\s*:?\s*\*\*\s*:?\s*/gi;
    const matches = [...rawText.matchAll(regex)];
    if (matches.length === 0) return null;

    for (let i = 0; i < matches.length; i++) {
      const titleRaw = matches[i][1].toLowerCase();
      const canonical = PREDICTION_SECTIONS.find((s) => s.toLowerCase() === titleRaw) || matches[i][1];
      const start = matches[i].index + matches[i][0].length;
      const end = i + 1 < matches.length ? matches[i + 1].index : rawText.length;
      let chunk = rawText.slice(start, end).trim();
      if (i === matches.length - 1) {
        chunk = chunk.replace(/\n\s*Note:.*$/is, "").trim();
      }
      result[canonical] = chunk;
    }
    return result;
  }

  function renderPredictionsFromText(rawText) {
    const cardsEl = $("predictions-cards");
    const rawWrap = $("predictions-raw-wrap");
    const parsed = parsePredictionSections(rawText);

    if (parsed && Object.keys(parsed).length >= 2) {
      cardsEl.innerHTML = PREDICTION_SECTIONS.filter((k) => parsed[k])
        .map(
          (title) =>
            `<div class="pred-card"><h4>${escapeHtml(title)}</h4><p>${renderSimpleMarkdown(parsed[title])}</p></div>`
        )
        .join("");

      const noteMatch = rawText.match(/Note:\s*(.+)$/im);
      if (noteMatch) {
        rawWrap.hidden = false;
        $("kundli-reading-body").innerHTML = `<p class="muted-xs">${escapeHtml(noteMatch[0])}</p>`;
      } else {
        rawWrap.hidden = true;
      }
    } else {
      cardsEl.innerHTML = "";
      rawWrap.hidden = false;
      $("kundli-reading-body").innerHTML = renderSimpleMarkdown(rawText);
    }
  }

  function renderPlanetTable(data) {
    const rows = [
      ...Object.entries(data.planets || {}).map(([name, p]) => [name, p, false]),
      ...Object.entries(data.outer_planets || {}).map(([name, p]) => [name, p, true]),
      ["Ascendant", data.ascendant, false],
    ];
    $("planet-table-body").innerHTML = rows
      .map(
        ([name, p, isOuter]) => `
        <tr class="${isOuter ? "is-outer" : ""}">
          <td><strong>${escapeHtml(name)}</strong></td>
          <td>${p.retrograde ? `<span class="retro-pill">R</span>` : "-"}</td>
          <td>${escapeHtml(p.rashi)}</td>
          <td>${escapeHtml(p.rashi_lord || "—")}</td>
          <td><code>${Number(p.degree_in_rashi).toFixed(2)}°</code></td>
          <td>${escapeHtml(p.nakshatra)} (P${p.pada})</td>
          <td>${escapeHtml(p.nakshatra_lord || "—")}</td>
          <td>${p.house}</td>
        </tr>`
      )
      .join("");
  }

  function getRefRashiIndex(data) {
    return chartMode === "moon" ? data.planets.Moon.rashi_index : data.ascendant.rashi_index;
  }

  function groupPlanetsForChart(data) {
    const refIdx = getRefRashiIndex(data);
    const map = {};
    for (let h = 1; h <= 12; h++) map[h] = [];

    const addBody = (name, p) => {
      const house = ((p.rashi_index - refIdx + 12) % 12) + 1;
      map[house].push({ name, ...p, displayHouse: house });
    };

    addBody("Ascendant", data.ascendant);
    for (const [name, p] of Object.entries(data.planets)) {
      addBody(name, p);
    }
    return map;
  }

  function renderNorthIndianChart(data) {
    const svg = $("kundli-svg");
    svg.innerHTML = "";
    const refIdx = getRefRashiIndex(data);
    const housePlanets = groupPlanetsForChart(data);

    $("chart-title").textContent =
      chartMode === "moon" ? "North Indian Moon (Chandra) Chart" : "North Indian Lagna Chart";

    svg.appendChild(
      createSvgEl("rect", {
        x: 0,
        y: 0,
        width: 400,
        height: 400,
        fill: "none",
        stroke: "hsl(29, 36%, 48%)",
        "stroke-width": 2.4,
      })
    );

    HOUSE_GEOMETRY.forEach(({ house, points, numPos, center }) => {
      const rashiNum = ((refIdx - 1 + (house - 1)) % 12) + 1;
      const poly = createSvgEl("polygon", {
        points,
        class: `house-poly${house === selectedHouse ? " is-selected" : ""}`,
        "data-house": house,
      });
      poly.addEventListener("click", () => {
        selectedHouse = house;
        renderNorthIndianChart(currentData);
        renderHouseInspector(currentData, house);
      });
      svg.appendChild(poly);

      const numText = createSvgEl("text", {
        x: numPos[0],
        y: numPos[1],
        "text-anchor": "middle",
        "dominant-baseline": "central",
        class: "rashi-num",
      });
      numText.textContent = String(rashiNum);
      svg.appendChild(numText);

      const occupants = housePlanets[house] || [];
      if (occupants.length > 0) {
        const lineHeight = 16;
        const rows = [];
        for (let i = 0; i < occupants.length; i += 2) {
          rows.push(occupants.slice(i, i + 2));
        }
        const startY = center[1] - ((rows.length - 1) * lineHeight) / 2;

        rows.forEach((row, rowIdx) => {
          const t = createSvgEl("text", {
            x: center[0],
            y: startY + rowIdx * lineHeight,
            "text-anchor": "middle",
            "dominant-baseline": "central",
            class: `planet-label${house === 1 && rowIdx === 0 && row[0].name === "Ascendant" ? " is-lagna" : ""}`,
          });
          t.textContent = row
            .map((p) => `${PLANET_SHORT[p.name] || p.name.slice(0, 2)}${p.retrograde ? "*" : ""}`)
            .join("  ");
          svg.appendChild(t);
        });
      }
    });
  }

  function renderHouseInspector(data, house) {
    const refIdx = getRefRashiIndex(data);
    const rashiNum = ((refIdx - 1 + (house - 1)) % 12) + 1;
    const [rashiEn, rashiVedic, rashiLord] = RASHIS[rashiNum - 1];
    const occupants = groupPlanetsForChart(data)[house] || [];

    $("inspector-title").textContent = `House ${house}${house === 1 ? (chartMode === "moon" ? " · Chandra" : " · Lagna") : ""}`;
    $("inspector-rashi").textContent = `${rashiEn} (${rashiVedic}) · Sign #${rashiNum} · Lord: ${rashiLord}`;

    const list = $("inspector-planets");
    if (occupants.length === 0) {
      list.innerHTML = `<li><span class="muted-copy">No planets placed here. Ruled by <strong>${escapeHtml(rashiLord)}</strong>.</span></li>`;
      return;
    }

    list.innerHTML = occupants
      .map(
        (p) => `
        <li>
          <strong>${escapeHtml(p.name)}</strong> (${escapeHtml(p.vedic_name)})${p.retrograde ? ` <span class="retro-pill">R</span>` : ""}
          <span class="inspector-meta">${escapeHtml(p.degree_dms)} · ${escapeHtml(p.nakshatra)} (Pada ${p.pada})</span>
        </li>`
      )
      .join("");
  }

  function renderDoshas(data) {
    const doshas = data.doshas || {};
    const ordered = [doshas.manglik, doshas.kalsarpa, doshas.sadhesati, doshas.pitra].filter(Boolean);
    $("dosha-cards").innerHTML = ordered
      .map((d) => {
        const badgeCls =
          d.level === "none" ? "is-none" : d.level === "mild" ? "is-mild" : "is-present";
        const extra = [];
        if (d.type) extra.push(`<p class="muted-xs"><strong>Type:</strong> ${escapeHtml(d.type)} Kaal Sarp</p>`);
        if (d.cancellations && d.cancellations.length) {
          extra.push(
            `<ul class="dosha-list">${d.cancellations.map((c) => `<li>${escapeHtml(c)}</li>`).join("")}</ul>`
          );
        }
        if (d.note) extra.push(`<p class="muted-xs">${escapeHtml(d.note)}</p>`);
        return `
          <article class="dosha-card">
            <div class="panel-head" style="margin-bottom:4px;">
              <h3>${escapeHtml(d.title)}</h3>
              <span class="status-badge ${badgeCls}">${escapeHtml(d.status)}</span>
            </div>
            <p class="muted-copy">${escapeHtml(d.summary)}</p>
            ${extra.join("")}
          </article>`;
      })
      .join("");
  }

  function renderDasha(data) {
    const dasha = data.dasha;
    if (!dasha) return;
    const cur = dasha.current || {};
    $("current-dasha-strip").innerHTML = [
      ["Mahadasha", cur.mahadasha, true],
      ["Antardasha", cur.antardasha, false],
      ["Pratyantardasha", cur.pratyantardasha, false],
    ]
      .filter(([, obj]) => Boolean(obj))
      .map(
        ([label, obj, isPrimary]) => `
        <div class="dasha-pill-card${isPrimary ? " is-primary" : ""}">
          <div class="dasha-level">${label}</div>
          <div class="dasha-lord">${escapeHtml(obj.planet)}</div>
          <div class="dasha-dates">${escapeHtml(obj.start)} → ${escapeHtml(obj.end)}</div>
        </div>`
      )
      .join("");

    const tbody = $("dasha-table-body");
    const rows = [];
    dasha.mahadashas.forEach((md) => {
      const isExpanded = expandedMahadasha === md.planet;
      rows.push(`
        <tr class="dasha-row${md.is_current ? " is-current" : ""}" data-md="${escapeHtml(md.planet)}">
          <td><strong>${escapeHtml(md.abbr)}</strong> · ${escapeHtml(md.planet)}${md.is_current ? " <span class=\"retro-pill\">NOW</span>" : ""}</td>
          <td><code>${escapeHtml(md.start)}</code></td>
          <td><code>${escapeHtml(md.end)}</code></td>
          <td>${md.years} yrs ${isExpanded ? "▾" : "▸"}</td>
        </tr>`);
      if (isExpanded && md.antardashas) {
        rows.push(`
          <tr class="antar-drawer">
            <td colspan="4">
              <div class="antar-grid">
                ${md.antardashas
                  .map(
                    (ad) => `
                  <div class="antar-chip${ad.is_current ? " is-current" : ""}">
                    <strong>${escapeHtml(md.abbr)}–${escapeHtml(ad.abbr)}</strong> (${escapeHtml(ad.planet)})<br/>
                    <span class="muted-xs">${escapeHtml(ad.start.split(" ")[0])} → ${escapeHtml(ad.end.split(" ")[0])}</span>
                  </div>`
                  )
                  .join("")}
              </div>
            </td>
          </tr>`);
      }
    });
    tbody.innerHTML = rows.join("");

    tbody.querySelectorAll("[data-md]").forEach((tr) => {
      tr.addEventListener("click", () => {
        const md = tr.getAttribute("data-md");
        expandedMahadasha = expandedMahadasha === md ? null : md;
        renderDasha(currentData);
      });
    });
  }

  function renderRemedies(data) {
    const rem = data.remedies;
    if (!rem) return;
    $("remedy-gemstones").innerHTML = (rem.gemstones || [])
      .map(
        (g) => `
        <div class="remedy-item">
          <strong>${escapeHtml(g.gem)}</strong> — ${escapeHtml(g.role)} (${escapeHtml(g.planet)})<br/>
          <span class="muted-xs">Substone: ${escapeHtml(g.substone)} · Metal: ${escapeHtml(g.metal)} · Finger: ${escapeHtml(g.finger)} · Day: ${escapeHtml(g.day)}</span>
        </div>`
      )
      .join("");

    $("remedy-rudraksha").innerHTML = (rem.rudraksha || [])
      .map(
        (r) => `
        <div class="remedy-item">
          <strong>${escapeHtml(r.mukhi)} Rudraksha</strong><br/>
          <span class="muted-xs">${escapeHtml(r.purpose)}</span>
        </div>`
      )
      .join("");

    $("sadhesati-remedy-badge").textContent = rem.sadhesati.is_active ? "Active" : "Preventive";
    $("sadhesati-remedy-summary").textContent = rem.sadhesati.summary;
    $("sadhesati-remedy-tips").innerHTML = (rem.sadhesati.tips || [])
      .map((t) => `<li>${escapeHtml(t)}</li>`)
      .join("");
    $("remedy-note").textContent = rem.general_note || "";
  }

  function renderFullReport(data) {
    currentData = data;
    const name = data.name || "Native";
    $("report-title").textContent = `${name} · Kundli Report`;
    $("report-subtitle").textContent = `${formatDisplayDate(data.birth_details.dob)}, ${(
      data.birth_details.time || ""
    ).slice(0, 5)} · ${data.location.city}, ${data.location.country}`;

    renderSummaryStrip(data);
    renderBasicDetails(data);
    renderPlanetTable(data);
    renderNorthIndianChart(data);
    renderHouseInspector(data, selectedHouse);
    renderDoshas(data);
    renderDasha(data);
    renderRemedies(data);
  }

  // ---------------------------------------------------------------------------
  // Navigation & Controls
  // ---------------------------------------------------------------------------
  function switchTab(target) {
    const showKundli = target === "kundli";
    $("tab-kundli").classList.toggle("is-active", showKundli);
    $("tab-kundli").setAttribute("aria-selected", String(showKundli));
    $("tab-palm").classList.toggle("is-active", !showKundli);
    $("tab-palm").setAttribute("aria-selected", String(!showKundli));
    $("panel-kundli").hidden = !showKundli;
    $("panel-palm").hidden = showKundli;
  }

  function switchReportSection(sectionName) {
    document.querySelectorAll(".report-tab").forEach((btn) => {
      btn.classList.toggle("is-active", btn.getAttribute("data-section") === sectionName);
    });
    document.querySelectorAll(".report-section").forEach((panel) => {
      panel.hidden = panel.getAttribute("data-section-panel") !== sectionName;
    });
  }

  $("tab-kundli").addEventListener("click", () => switchTab("kundli"));
  $("tab-palm").addEventListener("click", () => switchTab("palm"));

  document.querySelectorAll(".report-tab").forEach((btn) => {
    btn.addEventListener("click", () => switchReportSection(btn.getAttribute("data-section")));
  });

  document.querySelectorAll("[data-chart-mode]").forEach((btn) => {
    btn.addEventListener("click", () => {
      chartMode = btn.getAttribute("data-chart-mode");
      document.querySelectorAll("[data-chart-mode]").forEach((b) => {
        b.classList.toggle("is-active", b === btn);
      });
      if (currentData) {
        selectedHouse = 1;
        renderNorthIndianChart(currentData);
        renderHouseInspector(currentData, 1);
      }
    });
  });

  async function checkEngineStatus() {
    const chip = $("provider-status");
    try {
      const res = await fetch("/api/info");
      if (!res.ok) throw new Error();
      const info = await res.json();
      const st = info.ollama_status;
      if (st && st.reachable) {
        const installed = (st.installed_models || []).length;
        chip.textContent = `Ollama Online · ${info.models.kundli} (${installed} models)`;
        chip.classList.add("is-ready");
      } else {
        chip.textContent = "Ollama Offline (start ollama serve)";
        chip.classList.remove("is-ready");
      }
    } catch {
      chip.textContent = "Preview mode";
    }
  }

  async function loadSampleChart(saveToSidebar = false) {
    $("input-name").value = "Sample Native";
    $("input-dob").value = "1998-08-15";
    $("input-time").value = "14:30";
    $("input-city").value = "Patna";
    $("input-country").value = "India";
    $("input-gender").value = "Male";
    $("input-lat").value = "";
    $("input-lon").value = "";
    $("input-tz").value = "";

    try {
      const res = await fetchWithTimeout(
        "/api/kundli",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            name: "Sample Native",
            dob: "1998-08-15",
            time: "14:30",
            city: "Patna",
            country: "India",
            gender: "Male",
            latitude: 25.594095,
            longitude: 85.137565,
            timezone: "Asia/Kolkata",
            include_ai_reading: false,
          }),
        },
        15000
      );
      if (!res.ok) return;
      const json = await res.json();
      selectedHouse = 1;
      expandedMahadasha = json.planetary_data.dasha.current.mahadasha.planet;
      renderFullReport(json.planetary_data);
      renderDefaultPredictions(json.planetary_data);
      if (saveToSidebar) {
        upsertSavedKundli(json.planetary_data, "", null);
      }
    } catch {
      // Silent on offline preview
    }
  }

  $("load-sample-btn").addEventListener("click", () => {
    loadSampleChart(false);
    $("kundli-feedback").textContent = "Sample Kundli loaded.";
  });

  // ---------------------------------------------------------------------------
  // Kundli Submit: Phase 1 (Instant 7-tab Report) -> Phase 2 (Streamed Predictions)
  // ---------------------------------------------------------------------------
  $("kundli-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = $("submit-kundli");
    const feedback = $("kundli-feedback");
    const badge = $("kundli-ai-badge");
    const wantAi = $("input-ai").checked;

    const payload = {
      name: $("input-name").value.trim() || "Native",
      dob: $("input-dob").value,
      time: $("input-time").value,
      city: $("input-city").value.trim(),
      country: $("input-country").value.trim(),
      gender: $("input-gender").value || null,
      include_ai_reading: false,
    };

    const latVal = $("input-lat").value.trim();
    const lonVal = $("input-lon").value.trim();
    const tzVal = $("input-tz").value.trim();
    if (latVal && lonVal) {
      payload.latitude = Number(latVal);
      payload.longitude = Number(lonVal);
    }
    if (tzVal) payload.timezone = tzVal;

    btn.disabled = true;
    btn.textContent = "Calculating report...";
    feedback.textContent = "Calculating Vedic chart, Doshas & Dasha...";

    let planetaryData = null;
    let savedId = null;
    try {
      const res = await fetchWithTimeout(
        "/api/kundli",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        },
        25000
      );
      const json = await res.json();
      if (!res.ok) {
        throw new Error(json.detail || `Server returned ${res.status}`);
      }

      planetaryData = json.planetary_data;
      selectedHouse = 1;
      expandedMahadasha = planetaryData.dasha && planetaryData.dasha.current.mahadasha.planet;
      renderFullReport(planetaryData);
      renderDefaultPredictions(planetaryData);
      savedId = upsertSavedKundli(planetaryData, "", null);
      feedback.textContent = "Report ready & saved!";
    } catch (err) {
      const msg =
        err.name === "AbortError"
          ? "Location lookup timed out (25s). Try entering Latitude/Longitude manually."
          : err.message;
      feedback.textContent = `Error: ${msg}`;
      btn.disabled = false;
      btn.textContent = "Generate Kundli Report";
      return;
    }

    if (!wantAi) {
      badge.textContent = "Skipped";
      btn.disabled = false;
      btn.textContent = "Generate Kundli Report";
      return;
    }

    // Phase 2: Stream concise 6-category Hinglish predictions live
    const startTs = Date.now();
    badge.textContent = "Loading Ollama...";
    btn.textContent = "Generating predictions (0s)...";
    $("predictions-raw-wrap").hidden = false;
    $("kundli-reading-body").innerHTML = `<p class="muted-copy">Generating crisp section-wise Hinglish predictions via local Ollama...</p>`;

    const elapsedTimer = setInterval(() => {
      const secs = Math.floor((Date.now() - startTs) / 1000);
      btn.textContent = `Generating predictions (${secs}s)...`;
    }, 1000);

    try {
      const streamRes = await fetchWithTimeout(
        "/api/kundli-reading/stream",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ planetary_data: planetaryData }),
        },
        150000
      );

      if (!streamRes.ok || !streamRes.body) {
        throw new Error(`Stream endpoint returned HTTP ${streamRes.status}`);
      }

      const reader = streamRes.body.getReader();
      const decoder = new TextDecoder();
      let fullText = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        const chunk = decoder.decode(value, { stream: true });
        if (chunk) {
          if (!fullText) badge.textContent = "ollama:llama3.1";
          fullText += chunk;
          renderPredictionsFromText(fullText);
        }
      }

      if (!fullText.trim()) throw new Error("Ollama returned an empty response.");

      if (fullText.includes("[Ollama Error]")) {
        badge.textContent = "Ollama Error";
        feedback.textContent = "Report saved; Ollama error occurred.";
      } else {
        const totalSecs = ((Date.now() - startTs) / 1000).toFixed(1);
        badge.textContent = `ollama:llama3.1 · ${totalSecs}s`;
        feedback.textContent = `Full Kundli & Predictions ready in ${totalSecs}s!`;
        currentPredictionText = fullText;
        upsertSavedKundli(planetaryData, fullText, savedId);
      }
    } catch (err) {
      badge.textContent = "Ollama Offline";
      const msg =
        err.name === "AbortError"
          ? "Ollama response timed out (150s). Check Colab GPU (`!ollama ps`)."
          : err.message;
      $("predictions-raw-wrap").hidden = false;
      $("kundli-reading-body").innerHTML = `<p class="muted-copy">Full Kundli report ready hai! AI predictions ke liye local Ollama running hona zaroori hai.</p><p class="muted-xs" style="margin-top:6px;"><strong>Details:</strong> ${escapeHtml(msg)}</p>`;
      feedback.textContent = "Report ready; AI predictions unavailable.";
    } finally {
      clearInterval(elapsedTimer);
      btn.disabled = false;
      btn.textContent = "Generate Kundli Report";
    }
  });

  // ---------------------------------------------------------------------------
  // Palm Reading Upload
  // ---------------------------------------------------------------------------
  const fileInput = $("palm-file-input");
  const dropZone = $("drop-zone");
  const fileNameChip = $("palm-file-name");
  const submitPalmBtn = $("submit-palm");

  function handlePalmFile(file) {
    if (!file || !file.type.startsWith("image/")) {
      $("palm-feedback").textContent = "Please select a valid image file.";
      return;
    }
    selectedPalmFile = file;
    fileNameChip.hidden = false;
    fileNameChip.textContent = `${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
    submitPalmBtn.disabled = false;
    $("palm-feedback").textContent = "";

    const reader = new FileReader();
    reader.onload = (ev) => {
      $("original-preview").innerHTML = `<img src="${ev.target.result}" alt="Uploaded palm preview" />`;
    };
    reader.readAsDataURL(file);
  }

  fileInput.addEventListener("change", () => handlePalmFile(fileInput.files[0]));
  dropZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropZone.classList.add("is-dragover");
  });
  dropZone.addEventListener("dragleave", () => dropZone.classList.remove("is-dragover"));
  dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropZone.classList.remove("is-dragover");
    handlePalmFile(e.dataTransfer.files[0]);
  });

  $("palm-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!selectedPalmFile) return;

    const feedback = $("palm-feedback");
    const badge = $("palm-ai-badge");
    const body = $("palm-reading-body");

    submitPalmBtn.disabled = true;
    submitPalmBtn.textContent = "Enhancing & analyzing...";
    feedback.textContent = "";

    const formData = new FormData();
    formData.append("file", selectedPalmFile);

    try {
      const res = await fetchWithTimeout(
        "/api/palm-reading?include_preview=true",
        { method: "POST", body: formData },
        150000
      );
      const json = await res.json();

      const enhancedUrl = json.enhanced_preview || (json.detail && json.detail.enhanced_preview);
      if (enhancedUrl) {
        $("enhanced-preview").innerHTML = `<img src="${enhancedUrl}" alt="CLAHE enhanced palm preview" />`;
      }

      if (!res.ok) {
        badge.textContent = "Ollama Offline";
        const msg = (json.detail && json.detail.message) || json.detail || `Error ${res.status}`;
        body.innerHTML = `<p class="muted-copy">Palm image OpenCV se enhance ho gayi hai, lekin AI reading ke liye local Ollama (<code>minicpm-v</code>) running hona zaroori hai.</p><p class="muted-xs" style="margin-top:6px;"><strong>Details:</strong> ${escapeHtml(msg)}</p>`;
        feedback.textContent = "Enhanced preview ready; AI model offline.";
        return;
      }

      badge.textContent = json.provider || "ollama:minicpm-v";
      body.innerHTML = renderSimpleMarkdown(json.reading);
      feedback.textContent = "Palm reading complete!";
    } catch (err) {
      feedback.textContent = `Error: ${err.message}`;
    } finally {
      submitPalmBtn.disabled = false;
      submitPalmBtn.textContent = "Analyze Palm Lines";
    }
  });

  // Download Full Kundli Patrika PDF
  $("download-pdf-btn").addEventListener("click", async () => {
    if (!currentData) {
      $("kundli-feedback").textContent = "Generate or select a Kundli first.";
      return;
    }
    const btn = $("download-pdf-btn");
    const labelSpan = btn.querySelector("span");
    const origText = labelSpan ? labelSpan.textContent : "Download PDF";
    btn.disabled = true;
    if (labelSpan) labelSpan.textContent = "Preparing PDF...";

    try {
      const res = await fetchWithTimeout(
        "/api/kundli/pdf",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            planetary_data: currentData,
            prediction: currentPredictionText || "",
          }),
        },
        30000
      );
      if (!res.ok) {
        let detail = `HTTP ${res.status}`;
        try {
          const errJson = await res.json();
          detail = errJson.detail || detail;
        } catch {
          // ignore
        }
        throw new Error(detail);
      }

      const blob = await res.blob();
      const disp = res.headers.get("Content-Disposition") || "";
      const match = disp.match(/filename="([^"]+)"/);
      const safeName = (currentData.name || "Native").replace(/[^A-Za-z0-9_-]+/g, "_");
      const filename = match ? match[1] : `${safeName}_Kundli_Report.pdf`;

      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      $("kundli-feedback").textContent = `Downloaded ${filename}`;
    } catch (err) {
      $("kundli-feedback").textContent = `PDF error: ${err.message}`;
    } finally {
      btn.disabled = false;
      if (labelSpan) labelSpan.textContent = origText;
    }
  });

  // Boot
  renderSidebar();
  checkEngineStatus();
  if (savedKundlis.length > 0) {
    loadSavedRecordIntoView(savedKundlis[0].id);
  } else {
    loadSampleChart(true);
  }
})();
