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

  // Verified output for 15 August 1998, 14:30 IST, Patna, India (Lahiri Ayanamsa).
  const SAMPLE_KUNDLI = {
    name: "Sample Native",
    birth_details: { dob: "1998-08-15", time: "14:30:00", local_datetime: "1998-08-15T14:30:00+05:30" },
    location: { city: "Patna", country: "India", latitude: 25.594095, longitude: 85.137565, timezone: "Asia/Kolkata" },
    ayanamsa: { system: "Lahiri (SIDM_LAHIRI)", value_degrees: 23.837812 },
    summary: {
      lagna: "Scorpio (Vrishchika)",
      chandra_rashi: "Taurus (Vrishabha)",
      janma_nakshatra: "Krittika (Pada 3)",
      surya_rashi: "Cancer (Karka)",
    },
    ascendant: { rashi_index: 8, rashi: "Scorpio", rashi_vedic: "Vrishchika", rashi_lord: "Mars", degree_dms: `28°40'27.4"`, nakshatra: "Jyeshtha", pada: 4, house: 1, retrograde: false, vedic_name: "Lagna" },
    planets: {
      Sun: { rashi_index: 4, rashi: "Cancer", rashi_vedic: "Karka", degree_dms: `28°30'18.8"`, nakshatra: "Ashlesha", pada: 4, house: 9, retrograde: false, vedic_name: "Surya" },
      Moon: { rashi_index: 2, rashi: "Taurus", rashi_vedic: "Vrishabha", degree_dms: `05°43'06.3"`, nakshatra: "Krittika", pada: 3, house: 7, retrograde: false, vedic_name: "Chandra" },
      Mars: { rashi_index: 4, rashi: "Cancer", rashi_vedic: "Karka", degree_dms: `02°39'15.6"`, nakshatra: "Punarvasu", pada: 4, house: 9, retrograde: false, vedic_name: "Mangal" },
      Mercury: { rashi_index: 4, rashi: "Cancer", rashi_vedic: "Karka", degree_dms: `26°03'48.5"`, nakshatra: "Ashlesha", pada: 3, house: 9, retrograde: true, vedic_name: "Budha" },
      Jupiter: { rashi_index: 12, rashi: "Pisces", rashi_vedic: "Meena", degree_dms: `02°56'44.7"`, nakshatra: "Purva Bhadrapada", pada: 4, house: 5, retrograde: true, vedic_name: "Guru" },
      Venus: { rashi_index: 4, rashi: "Cancer", rashi_vedic: "Karka", degree_dms: `08°35'25.4"`, nakshatra: "Pushya", pada: 2, house: 9, retrograde: false, vedic_name: "Shukra" },
      Saturn: { rashi_index: 1, rashi: "Aries", rashi_vedic: "Mesha", degree_dms: `09°47'32.6"`, nakshatra: "Ashwini", pada: 3, house: 6, retrograde: false, vedic_name: "Shani" },
      Rahu: { rashi_index: 5, rashi: "Leo", rashi_vedic: "Simha", degree_dms: `07°54'07.3"`, nakshatra: "Magha", pada: 3, house: 10, retrograde: true, vedic_name: "Rahu" },
      Ketu: { rashi_index: 11, rashi: "Aquarius", rashi_vedic: "Kumbha", degree_dms: `07°54'07.3"`, nakshatra: "Shatabhisha", pada: 1, house: 4, retrograde: true, vedic_name: "Ketu" },
    },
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

  const SVG_NS = "http://www.w3.org/2000/svg";
  let currentData = SAMPLE_KUNDLI;
  let selectedHouse = 1;
  let selectedPalmFile = null;

  const $ = (id) => document.getElementById(id);

  function createSvgEl(tag, attrs = {}) {
    const el = document.createElementNS(SVG_NS, tag);
    for (const [key, val] of Object.entries(attrs)) {
      el.setAttribute(key, String(val));
    }
    return el;
  }

  function renderSummary(data) {
    const strip = $("summary-strip");
    const items = [
      ["Lagna", data.summary.lagna],
      ["Chandra Rashi", data.summary.chandra_rashi],
      ["Nakshatra", data.summary.janma_nakshatra],
      ["Surya Rashi", data.summary.surya_rashi],
    ];
    strip.innerHTML = items
      .map(
        ([label, value]) =>
          `<div class="summary-item"><span class="summary-label">${label}</span><span class="summary-value">${value}</span></div>`
      )
      .join("");
  }

  function groupPlanetsByHouse(data) {
    const map = {};
    for (let h = 1; h <= 12; h++) map[h] = [];
    map[1].push({ name: "Ascendant", ...data.ascendant });
    for (const [name, pdata] of Object.entries(data.planets)) {
      map[pdata.house].push({ name, ...pdata });
    }
    return map;
  }

  function renderNorthIndianChart(data) {
    const svg = $("kundli-svg");
    svg.innerHTML = "";
    const lagnaIdx = data.ascendant.rashi_index; // 1..12
    const housePlanets = groupPlanetsByHouse(data);

    // Outer frame border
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
      const rashiNum = ((lagnaIdx - 1 + (house - 1)) % 12) + 1;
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
        // Group planets in rows of 2 if crowded (e.g. 4 planets in House 9).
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
    const lagnaIdx = data.ascendant.rashi_index;
    const rashiNum = ((lagnaIdx - 1 + (house - 1)) % 12) + 1;
    const [rashiEn, rashiVedic, rashiLord] = RASHIS[rashiNum - 1];
    const occupants = groupPlanetsByHouse(data)[house] || [];

    $("inspector-title").textContent = `House ${house}${house === 1 ? " · Lagna" : ""}`;
    $("inspector-rashi").textContent = `${rashiEn} (${rashiVedic}) · Sign #${rashiNum} · Lord: ${rashiLord}`;

    const list = $("inspector-planets");
    if (occupants.length === 0) {
      list.innerHTML = `<li><span class="muted-copy">No planets placed here. Ruled by <strong>${rashiLord}</strong>.</span></li>`;
      return;
    }

    list.innerHTML = occupants
      .map(
        (p) => `
        <li>
          <strong>${p.name}</strong> (${p.vedic_name})${p.retrograde ? `<span class="retro-pill">R</span>` : ""}
          <span class="inspector-meta">${p.degree_dms} · ${p.nakshatra} (Pada ${p.pada})</span>
        </li>`
      )
      .join("");
  }

  function renderPlanetTable(data) {
    const rows = [["Ascendant", data.ascendant], ...Object.entries(data.planets)];
    $("planet-table-body").innerHTML = rows
      .map(
        ([name, p]) => `
        <tr>
          <td><strong>${name}</strong> <span class="muted-copy">(${p.vedic_name})</span>${p.retrograde ? `<span class="retro-pill">R</span>` : ""}</td>
          <td>${p.rashi} (${p.rashi_vedic})</td>
          <td><code>${p.degree_dms}</code></td>
          <td>${p.nakshatra} (P${p.pada})</td>
          <td>House ${p.house}</td>
        </tr>`
      )
      .join("");
  }

  function renderKundliView(data, subtitleText) {
    currentData = data;
    $("chart-title").textContent = `${data.name || "Native"} · Lagna Chart`;
    if (subtitleText) {
      $("chart-subtitle").textContent = subtitleText;
    } else {
      $("chart-subtitle").textContent = `${data.birth_details.dob}, ${data.birth_details.time.slice(0, 5)} · ${data.location.city}, ${data.location.country}`;
    }
    renderSummary(data);
    renderNorthIndianChart(data);
    renderHouseInspector(data, selectedHouse);
    renderPlanetTable(data);
  }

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

  // Tabs
  const tabKundli = $("tab-kundli");
  const tabPalm = $("tab-palm");
  const panelKundli = $("panel-kundli");
  const panelPalm = $("panel-palm");

  function switchTab(target) {
    const showKundli = target === "kundli";
    tabKundli.classList.toggle("is-active", showKundli);
    tabKundli.setAttribute("aria-selected", String(showKundli));
    tabPalm.classList.toggle("is-active", !showKundli);
    tabPalm.setAttribute("aria-selected", String(!showKundli));
    panelKundli.hidden = !showKundli;
    panelPalm.hidden = showKundli;
  }

  tabKundli.addEventListener("click", () => switchTab("kundli"));
  tabPalm.addEventListener("click", () => switchTab("palm"));

  // Load sample
  $("load-sample-btn").addEventListener("click", () => {
    $("input-name").value = "Sample Native";
    $("input-dob").value = "1998-08-15";
    $("input-time").value = "14:30";
    $("input-city").value = "Patna";
    $("input-country").value = "India";
    $("input-lat").value = "";
    $("input-lon").value = "";
    $("input-tz").value = "";
    selectedHouse = 1;
    renderKundliView(SAMPLE_KUNDLI, "Verified sample: 15 Aug 1998, 14:30 IST · Patna");
    $("kundli-feedback").textContent = "Sample Kundli loaded.";
  });

  // Safe XSS-escaped markdown renderer for **bold** headings inside AI readings
  function escapeHtml(text) {
    return text
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function renderSimpleMarkdown(text) {
    return escapeHtml(text).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  }

  // Helper: fetch with AbortController timeout so the UI never hangs forever
  async function fetchWithTimeout(url, options, timeoutMs) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    try {
      return await fetch(url, { ...options, signal: controller.signal });
    } finally {
      clearTimeout(timer);
    }
  }

  // Kundli submit: Phase 1 (instant chart) -> Phase 2 (live streaming AI reading)
  $("kundli-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = $("submit-kundli");
    const feedback = $("kundli-feedback");
    const body = $("kundli-reading-body");
    const badge = $("kundli-ai-badge");
    const wantAi = $("input-ai").checked;

    const payload = {
      name: $("input-name").value.trim() || "Native",
      dob: $("input-dob").value,
      time: $("input-time").value,
      city: $("input-city").value.trim(),
      country: $("input-country").value.trim(),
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
    btn.textContent = "Calculating chart...";
    feedback.textContent = "Fetching coordinates & Vedic positions...";

    let planetaryData = null;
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
      renderKundliView(planetaryData);
      feedback.textContent = "Chart ready!";
    } catch (err) {
      const msg = err.name === "AbortError"
        ? "Location lookup timed out (25s). Try entering Latitude/Longitude manually."
        : err.message;
      feedback.textContent = `Error: ${msg}`;
      btn.disabled = false;
      btn.textContent = "Generate Kundli & Chart";
      return;
    }

    if (!wantAi) {
      badge.textContent = "Skipped";
      body.innerHTML = `<p class="muted-copy">AI reading skipped. Chart and planetary table updated above.</p>`;
      btn.disabled = false;
      btn.textContent = "Generate Kundli & Chart";
      return;
    }

    // Phase 2: stream Hinglish reading live so Cloudflare never times out at 100s
    const startTs = Date.now();
    badge.textContent = "Loading Ollama...";
    body.innerHTML = `<p class="muted-copy">Chart ban gaya! Local Ollama se Hinglish reading aa rahi hai... (first run par model VRAM mein load hota hai, 15–45s lag sakte hain)</p>`;
    btn.textContent = "Generating reading (0s)...";

    const elapsedTimer = setInterval(() => {
      const secs = Math.floor((Date.now() - startTs) / 1000);
      btn.textContent = `Generating reading (${secs}s)...`;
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
          if (!fullText) {
            badge.textContent = "ollama:llama3.1";
          }
          fullText += chunk;
          body.innerHTML = renderSimpleMarkdown(fullText);
        }
      }

      if (!fullText.trim()) {
        throw new Error("Ollama returned an empty response.");
      }

      if (fullText.includes("[Ollama Error]")) {
        badge.textContent = "Ollama Error";
        feedback.textContent = "Chart ready; Ollama error occurred.";
      } else {
        const totalSecs = ((Date.now() - startTs) / 1000).toFixed(1);
        badge.textContent = `ollama:llama3.1 · ${totalSecs}s`;
        feedback.textContent = `Kundli & Hinglish reading ready in ${totalSecs}s!`;
      }
    } catch (err) {
      badge.textContent = "Ollama Offline";
      const msg = err.name === "AbortError"
        ? "Ollama response timed out (150s). Check Colab GPU (`!ollama ps`) and retry."
        : err.message;
      body.innerHTML = `<p class="muted-copy">Kundli chart calculate ho gaya! AI reading fail hui — check karein ki Colab mein local Ollama running hai (<code>!ollama ps</code>).</p><p class="muted-copy" style="margin-top:8px;"><strong>Details:</strong> ${escapeHtml(msg)}</p>`;
      feedback.textContent = "Chart ready; AI reading unavailable.";
    } finally {
      clearInterval(elapsedTimer);
      btn.disabled = false;
      btn.textContent = "Generate Kundli & Chart";
    }
  });

  // Palm upload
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
      const res = await fetch("/api/palm-reading?include_preview=true", {
        method: "POST",
        body: formData,
      });
      const json = await res.json();

      const enhancedUrl = json.enhanced_preview || (json.detail && json.detail.enhanced_preview);
      if (enhancedUrl) {
        $("enhanced-preview").innerHTML = `<img src="${enhancedUrl}" alt="CLAHE enhanced palm preview" />`;
      }

      if (!res.ok) {
        badge.textContent = "Ollama Offline";
        const msg = (json.detail && json.detail.message) || json.detail || `Error ${res.status}`;
        body.innerHTML = `<p class="muted-copy">Palm image OpenCV se enhance ho gayi hai (right side preview dekhein), lekin AI reading ke liye local Ollama (<code>llama3.2-vision</code>) start hona zaroori hai.</p><p class="muted-copy" style="margin-top:8px;"><strong>Details:</strong> ${msg}</p>`;
        feedback.textContent = "Enhanced preview ready; AI model offline.";
        return;
      }

      badge.textContent = json.provider || "AI Ready";
      body.innerHTML = renderSimpleMarkdown(json.reading);
      feedback.textContent = "Palm reading complete!";
    } catch (err) {
      feedback.textContent = `Error: ${err.message}`;
    } finally {
      submitPalmBtn.disabled = false;
      submitPalmBtn.textContent = "Analyze Palm Lines";
    }
  });

  // Initial render
  renderKundliView(SAMPLE_KUNDLI, "Verified sample: 15 Aug 1998, 14:30 IST · Patna");
  checkEngineStatus();
})();
