(() => {
  "use strict";

  const state = {
    allPanels: [],
    selectedBrands: new Set(),
    powerCategory: "all",
    maxWeight: 6.0,
    maxPrice: 400,
    onlyReal60: false,
    onlyUnder3kg: false,
    searchQuery: "",
    sortBy: "ratio_real_desc",
    expandedIds: new Set(),
    compareIds: [],
  };

  const MAX_COMPARE = 3;

  const els = {
    searchInput: document.getElementById("searchInput"),
    searchClearBtn: document.getElementById("searchClearBtn"),
    mobileFilterBtn: document.getElementById("mobileFilterBtn"),
    activeFilterCount: document.getElementById("activeFilterCount"),
    filtersSidebar: document.getElementById("filtersSidebar"),
    resetFiltersBtn: document.getElementById("resetFiltersBtn"),
    clearBrandsBtn: document.getElementById("clearBrandsBtn"),
    onlyReal60: document.getElementById("onlyReal60"),
    onlyUnder3kg: document.getElementById("onlyUnder3kg"),
    powerChips: document.getElementById("powerChips"),
    maxWeightRange: document.getElementById("maxWeightRange"),
    maxWeightValue: document.getElementById("maxWeightValue"),
    maxPriceRange: document.getElementById("maxPriceRange"),
    maxPriceValue: document.getElementById("maxPriceValue"),
    brandFilters: document.getElementById("brandFilters"),
    sortSelect: document.getElementById("sortSelect"),
    resultsCount: document.getElementById("resultsCount"),
    datasetMeta: document.getElementById("datasetMeta"),
    cardsContainer: document.getElementById("cardsContainer"),
    statShown: document.getElementById("statShown"),
    statLightest: document.getElementById("statLightest"),
    statBestRatio: document.getElementById("statBestRatio"),
    compareBar: document.getElementById("compareBar"),
    compareBarTitle: document.getElementById("compareBarTitle"),
    compareSlots: document.getElementById("compareSlots"),
    clearCompareBtn: document.getElementById("clearCompareBtn"),
    openCompareBtn: document.getElementById("openCompareBtn"),
    compareModal: document.getElementById("compareModal"),
    closeCompareBtn: document.getElementById("closeCompareBtn"),
    compareTableWrap: document.getElementById("compareTableWrap"),
  };

  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function safeUrl(raw) {
    try {
      const parsed = new URL(String(raw || ""));
      if (parsed.protocol === "http:" || parsed.protocol === "https:") {
        return parsed.href;
      }
    } catch {
      return "";
    }
    return "";
  }

  function formatNumber(val, decimals = 1) {
    const num = Number(val);
    if (!Number.isFinite(num)) return "—";
    return num.toFixed(decimals).replace(".", ",");
  }

  function formatDate(isoString) {
    if (!isoString) return "";
    const dt = new Date(isoString);
    if (Number.isNaN(dt.getTime())) return "";
    return dt.toLocaleDateString("sk-SK", {
      day: "numeric",
      month: "short",
      year: "numeric",
    });
  }

  function normalizeText(str) {
    return String(str || "")
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "");
  }

  function getActiveFilterCount() {
    let count = 0;
    if (state.selectedBrands.size > 0) count += state.selectedBrands.size;
    if (state.powerCategory !== "all") count += 1;
    if (state.maxWeight < Number(els.maxWeightRange.max)) count += 1;
    if (state.maxPrice < Number(els.maxPriceRange.max)) count += 1;
    if (state.onlyReal60) count += 1;
    if (state.onlyUnder3kg) count += 1;
    if (state.searchQuery.trim()) count += 1;
    return count;
  }

  function buildBrandFilters() {
    const counts = new Map();
    for (const p of state.allPanels) {
      counts.set(p.brand, (counts.get(p.brand) || 0) + 1);
    }
    const brands = Array.from(counts.keys()).sort((a, b) => a.localeCompare(b, "sk"));

    els.brandFilters.innerHTML = brands
      .map((brand) => {
        const checked = state.selectedBrands.has(brand) ? "checked" : "";
        const id = `brand-${normalizeText(brand).replace(/[^a-z0-9]+/g, "-")}`;
        return `
          <label class="brand-item" for="${id}">
            <span class="brand-item-left">
              <input type="checkbox" id="${id}" value="${escapeHtml(brand)}" ${checked} />
              <span>${escapeHtml(brand)}</span>
            </span>
            <span class="brand-count">${counts.get(brand)}</span>
          </label>
        `;
      })
      .join("");
  }

  function getFilteredPanels() {
    const query = normalizeText(state.searchQuery.trim());
    return state.allPanels.filter((p) => {
      if (state.selectedBrands.size > 0 && !state.selectedBrands.has(p.brand)) {
        return false;
      }
      if (state.powerCategory !== "all" && p.category_power !== state.powerCategory) {
        return false;
      }
      if (p.weight_kg > state.maxWeight) {
        return false;
      }
      if (p.price_eur > state.maxPrice) {
        return false;
      }
      if (state.onlyReal60 && p.real_power_w < 60) {
        return false;
      }
      if (state.onlyUnder3kg && p.weight_kg > 3.0) {
        return false;
      }
      if (query) {
        const haystack = normalizeText(
          `${p.brand} ${p.model} ${p.outputs} ${p.note} ${p.category_power}`
        );
        if (!haystack.includes(query)) return false;
      }
      return true;
    });
  }

  function sortPanels(items) {
    const copy = [...items];
    switch (state.sortBy) {
      case "weight_asc":
        copy.sort((a, b) => a.weight_kg - b.weight_kg || b.real_power_w - a.real_power_w);
        break;
      case "price_asc":
        copy.sort((a, b) => a.price_eur - b.price_eur || a.weight_kg - b.weight_kg);
        break;
      case "ratio_rated_desc":
        copy.sort((a, b) => b.power_to_weight_rated - a.power_to_weight_rated);
        break;
      case "price_per_w_asc":
        copy.sort((a, b) => a.price_per_real_w - b.price_per_real_w);
        break;
      case "real_power_desc":
        copy.sort((a, b) => b.real_power_w - a.real_power_w || a.weight_kg - b.weight_kg);
        break;
      case "ratio_real_desc":
      default:
        copy.sort((a, b) => b.power_to_weight_real - a.power_to_weight_real);
        break;
    }
    return copy;
  }

  function renderReviewsColumn(items, type, modelName) {
    const valid = (Array.isArray(items) ? items : []).filter((item) => safeUrl(item?.url));
    if (valid.length === 0) {
      const searchUrl =
        type === "youtube"
          ? `https://www.youtube.com/results?search_query=${encodeURIComponent(`${modelName} solar panel review test`)}`
          : `https://duckduckgo.com/?q=${encodeURIComponent(`${modelName} solar panel review real world output test`)}`;
      const label =
        type === "youtube" ? "Vyhľadať testy na YouTube" : "Vyhľadať recenzie na DuckDuckGo";
      return `
        <div class="review-empty">
          Zatiaľ nie sú uložené žiadne odkazy.
          <a href="${escapeHtml(searchUrl)}" target="_blank" rel="noopener noreferrer">${label} ↗</a>
        </div>
      `;
    }

    return `
      <ul class="review-list">
        ${valid
          .map((item) => {
            const href = safeUrl(item.url);
            const title = escapeHtml(item.title || href);
            const extra =
              type === "youtube"
                ? item.channel
                  ? `<span class="review-channel">Kanál: ${escapeHtml(item.channel)}</span>`
                  : ""
                : item.snippet
                  ? `<span class="review-snippet">${escapeHtml(item.snippet)}</span>`
                  : "";
            return `
              <li class="review-item">
                <a href="${escapeHtml(href)}" target="_blank" rel="noopener noreferrer">${title} ↗</a>
                ${extra}
              </li>
            `;
          })
          .join("")}
      </ul>
    `;
  }

  function renderCard(panel, topRatio) {
    const isExpanded = state.expandedIds.has(panel.id);
    const maxPowerScale = 120;
    const stcPct = Math.min((panel.rated_power_w / maxPowerScale) * 100, 100);
    const realPct = Math.min((panel.real_power_w / maxPowerScale) * 100, 100);
    const targetPct = (60 / maxPowerScale) * 100;

    const badges = [];
    if (panel.real_power_w >= 60 && panel.weight_kg <= 3.3) {
      badges.push(`<span class="status-badge hike">Top na turistiku (~60 W+)</span>`);
    } else if (panel.real_power_w >= 60) {
      badges.push(`<span class="status-badge target">Reálny výkon ≥ 60 W</span>`);
    }
    if (panel.power_to_weight_real >= topRatio - 0.1) {
      badges.push(`<span class="status-badge hike">Najlepší pomer W/kg</span>`);
    }
    if (panel.weight_kg >= 4.8) {
      badges.push(`<span class="status-badge heavy">Ťažší (skôr do kempu)</span>`);
    }

    const reviewCount =
      (Array.isArray(panel.reviews) ? panel.reviews.length : 0) +
      (Array.isArray(panel.youtube_reviews) ? panel.youtube_reviews.length : 0);

    const productUrl = safeUrl(panel.product_url);
    let productDomain = "";
    if (productUrl) {
      try {
        productDomain = new URL(productUrl).hostname.replace(/^www\./, "");
      } catch {
        productDomain = "";
      }
    }
    const productLinkHref =
      productUrl ||
      `https://duckduckgo.com/?q=${encodeURIComponent(`${panel.model} solar panel official`)}`;
    const productLinkLabel = productUrl ? "Stránka produktu ↗" : "Nájsť produkt ↗";

    const ddgFallback = `https://duckduckgo.com/?q=${encodeURIComponent(`${panel.model} solar panel review real world output`)}`;

    const isSelectedCompare = state.compareIds.includes(panel.id);
    const compareDisabled = !isSelectedCompare && state.compareIds.length >= MAX_COMPARE;

    return `
      <article class="product-card ${isSelectedCompare ? "selected-compare" : ""}" data-id="${escapeHtml(panel.id)}">
        <div class="card-visual" aria-hidden="true">
          <div>
            <div class="visual-watts">${panel.rated_power_w} W</div>
            <div class="visual-sub">STC štítok</div>
          </div>
          <div class="visual-real">≈ ${panel.real_power_w} W reál</div>
        </div>

        <div class="card-main">
          <div class="card-top-meta">
            <span class="brand-tag">${escapeHtml(panel.brand)}</span>
            ${badges.join("")}
            <button
              type="button"
              class="compare-toggle ${isSelectedCompare ? "active" : ""}"
              data-compare-id="${escapeHtml(panel.id)}"
              aria-pressed="${isSelectedCompare ? "true" : "false"}"
              ${compareDisabled ? 'disabled title="Môžeš porovnať maximálne 3 modely naraz"' : ""}
            >
              ${isSelectedCompare ? "✓ V porovnaní" : "+ Porovnať"}
            </button>
          </div>

          <h3 class="card-title">
            <a class="product-title-link" href="${escapeHtml(productLinkHref)}" target="_blank" rel="noopener noreferrer">
              ${escapeHtml(panel.model)}
            </a>
          </h3>
          <p class="card-note">${escapeHtml(panel.note)}</p>

          <div class="power-bar-wrap" aria-label="Reálny výkon ${panel.real_power_w} W zo štítkových ${panel.rated_power_w} W">
            <div class="power-bar-track">
              <div class="power-bar-stc" style="width:${stcPct.toFixed(1)}%"></div>
              <div class="power-bar-real" style="width:${realPct.toFixed(1)}%"></div>
              <div class="power-bar-target" style="left:${targetPct.toFixed(1)}%" title="Cieľ: 60 W reálne"></div>
            </div>
            <div class="power-bar-labels">
              <span>Odhad reálne: <strong>${panel.real_power_w} W</strong></span>
              <span>Oranžová čiara: cieľ 60 W · STC: ${panel.rated_power_w} W</span>
            </div>
          </div>

          <div class="specs-row">
            <span class="spec-pill">Hmotnosť: <strong>${formatNumber(panel.weight_kg, 2)} kg</strong></span>
            ${panel.dimensions_cm ? `<span class="spec-pill">Rozmer: <strong>${escapeHtml(panel.dimensions_cm)}</strong></span>` : ""}
            <span class="spec-pill">Pomer: <strong>${formatNumber(panel.power_to_weight_real, 1)} W/kg</strong> (reál)</span>
            <span class="spec-pill">STC/kg: <strong>${formatNumber(panel.power_to_weight_rated, 1)} W/kg</strong></span>
            <span class="spec-pill">Účinnosť: <strong>${formatNumber(panel.efficiency_pct, 1)} %</strong></span>
          </div>

          <div class="outputs-line"><strong>Výstupy:</strong> ${escapeHtml(panel.outputs)}</div>
        </div>

        <div class="card-side">
          <div class="price-block">
            <span class="price-label">Orientačná cena</span>
            <span class="price-value">≈ ${panel.price_eur} €</span>
            <span class="price-unit">${formatNumber(panel.price_per_real_w, 2)} € / reálny W</span>
          </div>

          <div class="side-actions">
            <a
              class="btn-product-link"
              href="${escapeHtml(productLinkHref)}"
              target="_blank"
              rel="noopener noreferrer"
              ${productDomain ? `title="${escapeHtml(productDomain)}"` : ""}
            >
              ${productLinkLabel}
            </a>
            <button
              type="button"
              class="btn-reviews ${isExpanded ? "open" : ""}"
              data-toggle-id="${escapeHtml(panel.id)}"
              aria-expanded="${isExpanded ? "true" : "false"}"
            >
              ${isExpanded ? "Skryť recenzie" : `Recenzie a testy${reviewCount ? ` (${reviewCount})` : ""}`}
            </button>
            <a class="btn-secondary-link" href="${escapeHtml(ddgFallback)}" target="_blank" rel="noopener noreferrer">
              Hľadať aktuálne testy ↗
            </a>
            ${productDomain ? `<span class="product-domain">${escapeHtml(productDomain)}</span>` : ""}
          </div>
        </div>

        <div class="reviews-drawer" data-drawer-id="${escapeHtml(panel.id)}" ${isExpanded ? "" : "hidden"}>
          <div class="review-col">
            <h4>Písomné recenzie a testy</h4>
            ${renderReviewsColumn(panel.reviews, "web", panel.model)}
          </div>
          <div class="review-col">
            <h4>YouTube videorecenzie</h4>
            ${renderReviewsColumn(panel.youtube_reviews, "youtube", panel.model)}
          </div>
        </div>
      </article>
    `;
  }

  function updateUI() {
    const filtered = sortPanels(getFilteredPanels());
    const activeCount = getActiveFilterCount();

    els.activeFilterCount.textContent = String(activeCount);
    els.activeFilterCount.hidden = activeCount === 0;
    els.clearBrandsBtn.hidden = state.selectedBrands.size === 0;
    els.searchClearBtn.hidden = !state.searchQuery;

    els.statShown.textContent = String(filtered.length);
    if (filtered.length > 0) {
      const lightest = Math.min(...filtered.map((p) => p.weight_kg));
      const bestRatio = Math.max(...filtered.map((p) => p.power_to_weight_real));
      els.statLightest.textContent = formatNumber(lightest, 2);
      els.statBestRatio.textContent = formatNumber(bestRatio, 1);
    } else {
      els.statLightest.textContent = "—";
      els.statBestRatio.textContent = "—";
    }

    const total = state.allPanels.length;
    els.resultsCount.textContent =
      filtered.length === total
        ? `Zobrazených všetkých ${total} modelov`
        : `Zobrazených ${filtered.length} z ${total} modelov`;

    if (filtered.length === 0) {
      els.cardsContainer.innerHTML = `
        <div class="state-card">
          <p><strong>Žiadny panel nevyhovuje zvoleným filtrom.</strong></p>
          <p>Skús zvýšiť maximálnu hmotnosť alebo cenu, prípadne vynulovať filtre.</p>
          <button id="emptyResetBtn" class="btn-reviews" type="button">Vynulovať filtre</button>
        </div>
      `;
      const btn = document.getElementById("emptyResetBtn");
      if (btn) btn.addEventListener("click", resetFilters);
      return;
    }

    const globalBestRatio = Math.max(...state.allPanels.map((p) => p.power_to_weight_real));
    els.cardsContainer.innerHTML = filtered
      .map((panel) => renderCard(panel, globalBestRatio))
      .join("");
    updateCompareBar();
  }

  function getComparedPanels() {
    return state.compareIds
      .map((id) => state.allPanels.find((p) => p.id === id))
      .filter(Boolean);
  }

  function toggleCompare(id) {
    const idx = state.compareIds.indexOf(id);
    if (idx !== -1) {
      state.compareIds.splice(idx, 1);
    } else if (state.compareIds.length < MAX_COMPARE) {
      state.compareIds.push(id);
    }
    updateUI();
    if (!els.compareModal.hidden) {
      if (state.compareIds.length < 2) {
        closeCompareModal();
      } else {
        renderCompareModal();
      }
    }
  }

  function updateCompareBar() {
    const selected = getComparedPanels();
    const hasAny = selected.length > 0;
    els.compareBar.hidden = !hasAny;
    document.body.classList.toggle("has-compare-bar", hasAny);
    if (!hasAny) return;

    els.compareBarTitle.textContent = `Porovnanie (${selected.length} / ${MAX_COMPARE})`;
    const slotsHtml = [];
    for (let i = 0; i < MAX_COMPARE; i += 1) {
      const panel = selected[i];
      if (panel) {
        slotsHtml.push(`
          <span class="compare-slot filled">
            <span class="compare-slot-name" title="${escapeHtml(panel.model)}">${escapeHtml(panel.model)}</span>
            <button type="button" class="compare-slot-remove" data-remove-compare="${escapeHtml(panel.id)}" aria-label="Odstrániť ${escapeHtml(panel.model)}">×</button>
          </span>
        `);
      } else {
        slotsHtml.push(`<span class="compare-slot empty">+ Model ${i + 1}</span>`);
      }
    }
    els.compareSlots.innerHTML = slotsHtml.join("");
    els.openCompareBtn.disabled = selected.length < 2;
    els.openCompareBtn.textContent =
      selected.length < 2
        ? "Vyber ešte 1 model"
        : `Porovnať vedľa seba (${selected.length})`;
  }

  function renderCompareLinks(items, type) {
    const valid = (Array.isArray(items) ? items : []).filter((item) => safeUrl(item?.url));
    if (valid.length === 0) {
      return `<span style="color:var(--text-muted);font-size:0.8rem">—</span>`;
    }
    return `
      <ul class="cmp-links-list">
        ${valid
          .slice(0, 3)
          .map((item) => {
            const href = safeUrl(item.url);
            const label = escapeHtml(item.title || href);
            return `<li><a href="${escapeHtml(href)}" target="_blank" rel="noopener noreferrer">${label} ↗</a></li>`;
          })
          .join("")}
      </ul>
    `;
  }

  function renderMetricRow(label, panels, getter, formatter, mode) {
    const values = panels.map(getter);
    const bestVal =
      mode === "max"
        ? Math.max(...values)
        : mode === "min"
          ? Math.min(...values)
          : null;
    const allEqual = values.every((v) => v === values[0]);

    return `
      <tr>
        <td class="metric-col">${escapeHtml(label)}</td>
        ${panels
          .map((p, idx) => {
            const val = values[idx];
            const isBest = bestVal !== null && !allEqual && val === bestVal;
            return `
              <td class="${isBest ? "cmp-best" : ""}">
                ${formatter(val, p)}${isBest ? '<span class="cmp-best-tag">Top</span>' : ""}
              </td>
            `;
          })
          .join("")}
      </tr>
    `;
  }

  function renderCompareModal() {
    const panels = getComparedPanels();
    if (panels.length < 2) {
      els.compareTableWrap.innerHTML = `<p>Vyber aspoň 2 modely na porovnanie.</p>`;
      return;
    }

    const headCols = panels
      .map((p) => {
        const url = safeUrl(p.product_url);
        return `
          <th>
            <div class="compare-head-card">
              <div class="compare-head-top">
                <span class="brand-tag">${escapeHtml(p.brand)}</span>
                <button type="button" class="compare-remove-btn" data-remove-compare="${escapeHtml(p.id)}" aria-label="Odstrániť ${escapeHtml(p.model)}">×</button>
              </div>
              <strong class="compare-model-name">${escapeHtml(p.model)}</strong>
              ${url ? `<a class="compare-link-inline" href="${escapeHtml(url)}" target="_blank" rel="noopener noreferrer">Stránka produktu ↗</a>` : ""}
            </div>
          </th>
        `;
      })
      .join("");

    els.compareTableWrap.innerHTML = `
      <table class="compare-table">
        <thead>
          <tr>
            <th class="metric-col">Parameter</th>
            ${headCols}
          </tr>
        </thead>
        <tbody>
          ${renderMetricRow("Kategória výkonu", panels, (p) => p.category_power, (v) => escapeHtml(v), null)}
          ${renderMetricRow("Štítkový výkon (STC)", panels, (p) => p.rated_power_w, (v) => `${v} W`, "max")}
          ${renderMetricRow("Odhad reálneho výkonu", panels, (p) => p.real_power_w, (v) => `≈ ${v} W`, "max")}
          ${renderMetricRow("Hmotnosť", panels, (p) => p.weight_kg, (v) => `${formatNumber(v, 2)} kg`, "min")}
          ${renderMetricRow("Rozmer (zložený)", panels, (p) => p.dimensions_cm || "—", (v) => escapeHtml(v), null)}
          ${renderMetricRow("Orientačná cena", panels, (p) => p.price_eur, (v) => `≈ ${v} €`, "min")}
          ${renderMetricRow("Pomer reálny W / kg", panels, (p) => p.power_to_weight_real, (v) => `${formatNumber(v, 1)} W/kg`, "max")}
          ${renderMetricRow("Pomer STC W / kg", panels, (p) => p.power_to_weight_rated, (v) => `${formatNumber(v, 1)} W/kg`, "max")}
          ${renderMetricRow("Cena za 1 reálny W", panels, (p) => p.price_per_real_w, (v) => `${formatNumber(v, 2)} € / W`, "min")}
          ${renderMetricRow("Účinnosť článkov", panels, (p) => p.efficiency_pct, (v) => `${formatNumber(v, 1)} %`, "max")}
          <tr>
            <td class="metric-col">Výstupy</td>
            ${panels.map((p) => `<td>${escapeHtml(p.outputs)}</td>`).join("")}
          </tr>
          <tr>
            <td class="metric-col">Poznámka</td>
            ${panels.map((p) => `<td>${escapeHtml(p.note)}</td>`).join("")}
          </tr>
          <tr>
            <td class="metric-col">Písomné recenzie</td>
            ${panels.map((p) => `<td>${renderCompareLinks(p.reviews, "web")}</td>`).join("")}
          </tr>
          <tr>
            <td class="metric-col">YouTube testy</td>
            ${panels.map((p) => `<td>${renderCompareLinks(p.youtube_reviews, "youtube")}</td>`).join("")}
          </tr>
        </tbody>
      </table>
    `;
  }

  function openCompareModal() {
    if (state.compareIds.length < 2) return;
    renderCompareModal();
    els.compareModal.hidden = false;
    document.body.style.overflow = "hidden";
  }

  function closeCompareModal() {
    els.compareModal.hidden = true;
    document.body.style.overflow = "";
  }

  function resetFilters() {
    state.selectedBrands.clear();
    state.powerCategory = "all";
    state.maxWeight = Number(els.maxWeightRange.max);
    state.maxPrice = Number(els.maxPriceRange.max);
    state.onlyReal60 = false;
    state.onlyUnder3kg = false;
    state.searchQuery = "";

    els.searchInput.value = "";
    els.onlyReal60.checked = false;
    els.onlyUnder3kg.checked = false;
    els.maxWeightRange.value = String(state.maxWeight);
    els.maxWeightValue.textContent = `${formatNumber(state.maxWeight, 1)} kg`;
    els.maxPriceRange.value = String(state.maxPrice);
    els.maxPriceValue.textContent = `${state.maxPrice} €`;

    for (const chip of els.powerChips.querySelectorAll(".chip")) {
      chip.classList.toggle("active", chip.dataset.power === "all");
    }
    buildBrandFilters();
    updateUI();
  }

  function bindEvents() {
    els.searchInput.addEventListener("input", (e) => {
      state.searchQuery = e.target.value;
      updateUI();
    });

    els.searchClearBtn.addEventListener("click", () => {
      state.searchQuery = "";
      els.searchInput.value = "";
      els.searchInput.focus();
      updateUI();
    });

    els.mobileFilterBtn.addEventListener("click", () => {
      const open = els.filtersSidebar.classList.toggle("open");
      els.mobileFilterBtn.setAttribute("aria-expanded", String(open));
    });

    els.resetFiltersBtn.addEventListener("click", resetFilters);

    els.clearBrandsBtn.addEventListener("click", () => {
      state.selectedBrands.clear();
      buildBrandFilters();
      updateUI();
    });

    els.onlyReal60.addEventListener("change", (e) => {
      state.onlyReal60 = e.target.checked;
      updateUI();
    });

    els.onlyUnder3kg.addEventListener("change", (e) => {
      state.onlyUnder3kg = e.target.checked;
      if (state.onlyUnder3kg && state.maxWeight < 3.0) {
        state.maxWeight = 3.0;
        els.maxWeightRange.value = "3.0";
        els.maxWeightValue.textContent = "3,0 kg";
      }
      updateUI();
    });

    els.powerChips.addEventListener("click", (e) => {
      const btn = e.target.closest(".chip");
      if (!btn) return;
      state.powerCategory = btn.dataset.power || "all";
      for (const chip of els.powerChips.querySelectorAll(".chip")) {
        chip.classList.toggle("active", chip === btn);
      }
      updateUI();
    });

    els.maxWeightRange.addEventListener("input", (e) => {
      state.maxWeight = Number(e.target.value);
      els.maxWeightValue.textContent = `${formatNumber(state.maxWeight, 1)} kg`;
      updateUI();
    });

    els.maxPriceRange.addEventListener("input", (e) => {
      state.maxPrice = Number(e.target.value);
      els.maxPriceValue.textContent = `${state.maxPrice} €`;
      updateUI();
    });

    els.brandFilters.addEventListener("change", (e) => {
      const input = e.target;
      if (!input || input.type !== "checkbox") return;
      if (input.checked) {
        state.selectedBrands.add(input.value);
      } else {
        state.selectedBrands.delete(input.value);
      }
      updateUI();
    });

    els.sortSelect.addEventListener("change", (e) => {
      state.sortBy = e.target.value;
      updateUI();
    });

    els.cardsContainer.addEventListener("click", (e) => {
      const compareBtn = e.target.closest("[data-compare-id]");
      if (compareBtn) {
        toggleCompare(compareBtn.dataset.compareId);
        return;
      }

      const btn = e.target.closest("[data-toggle-id]");
      if (!btn) return;
      const id = btn.dataset.toggleId;
      if (!id) return;
      if (state.expandedIds.has(id)) {
        state.expandedIds.delete(id);
      } else {
        state.expandedIds.add(id);
      }
      const drawer = els.cardsContainer.querySelector(`[data-drawer-id="${CSS.escape(id)}"]`);
      const expanded = state.expandedIds.has(id);
      if (drawer) drawer.hidden = !expanded;
      btn.classList.toggle("open", expanded);
      btn.setAttribute("aria-expanded", String(expanded));
      const panel = state.allPanels.find((p) => p.id === id);
      const count =
        panel
          ? (Array.isArray(panel.reviews) ? panel.reviews.length : 0) +
            (Array.isArray(panel.youtube_reviews) ? panel.youtube_reviews.length : 0)
          : 0;
      btn.textContent = expanded
        ? "Skryť recenzie"
        : `Recenzie a testy${count ? ` (${count})` : ""}`;
    });

    els.compareBar.addEventListener("click", (e) => {
      const rmBtn = e.target.closest("[data-remove-compare]");
      if (rmBtn) toggleCompare(rmBtn.dataset.removeCompare);
    });

    els.clearCompareBtn.addEventListener("click", () => {
      state.compareIds = [];
      closeCompareModal();
      updateUI();
    });

    els.openCompareBtn.addEventListener("click", openCompareModal);
    els.closeCompareBtn.addEventListener("click", closeCompareModal);

    els.compareModal.addEventListener("click", (e) => {
      if (e.target.closest("[data-close-compare]")) {
        closeCompareModal();
        return;
      }
      const rmBtn = e.target.closest("[data-remove-compare]");
      if (rmBtn) toggleCompare(rmBtn.dataset.removeCompare);
    });

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !els.compareModal.hidden) {
        closeCompareModal();
      }
    });
  }

  async function init() {
    bindEvents();
    try {
      const response = await fetch("./data.json", { cache: "no-store" });
      if (!response.ok) {
        throw new Error(`HTTP ${response.status} pri načítaní data.json`);
      }
      const payload = await response.json();
      const panels = Array.isArray(payload) ? payload : payload.panels;
      if (!Array.isArray(panels)) {
        throw new Error("Neplatný formát data.json");
      }

      state.allPanels = panels.map((p) => ({
        ...p,
        weight_kg: Number(p.weight_kg),
        price_eur: Number(p.price_eur),
        rated_power_w: Number(p.rated_power_w),
        real_power_w: Number(p.real_power_w),
        power_to_weight_rated:
          Number(p.power_to_weight_rated) ||
          Math.round((Number(p.rated_power_w) / Number(p.weight_kg)) * 10) / 10,
        power_to_weight_real:
          Number(p.power_to_weight_real) ||
          Math.round((Number(p.real_power_w) / Number(p.weight_kg)) * 10) / 10,
        price_per_real_w:
          Number(p.price_per_real_w) ||
          Math.round((Number(p.price_eur) / Number(p.real_power_w)) * 100) / 100,
        efficiency_pct: Number(p.efficiency_pct) || 22.0,
      }));

      // Prispôsob horný limit sliderov podľa dát
      const maxW = Math.ceil(Math.max(...state.allPanels.map((p) => p.weight_kg)) * 10) / 10;
      const maxP = Math.ceil(Math.max(...state.allPanels.map((p) => p.price_eur)) / 10) * 10;
      els.maxWeightRange.max = String(Math.max(maxW, 6.0));
      els.maxWeightRange.value = els.maxWeightRange.max;
      state.maxWeight = Number(els.maxWeightRange.max);
      els.maxWeightValue.textContent = `${formatNumber(state.maxWeight, 1)} kg`;
      const weightScaleMax = els.maxWeightRange.nextElementSibling?.lastElementChild;
      if (weightScaleMax) {
        weightScaleMax.textContent = `${formatNumber(state.maxWeight, 1)} kg`;
      }

      els.maxPriceRange.max = String(Math.max(maxP, 400));
      els.maxPriceRange.value = els.maxPriceRange.max;
      state.maxPrice = Number(els.maxPriceRange.max);
      els.maxPriceValue.textContent = `${state.maxPrice} €`;
      const priceScaleMax = els.maxPriceRange.nextElementSibling?.lastElementChild;
      if (priceScaleMax) {
        priceScaleMax.textContent = `${state.maxPrice} €`;
      }

      const updated = formatDate(payload.generated_at);
      if (updated) {
        els.datasetMeta.textContent = `Dáta aktualizované: ${updated}`;
      }

      buildBrandFilters();
      updateUI();
    } catch (err) {
      els.resultsCount.textContent = "Chyba pri načítaní dát";
      els.cardsContainer.innerHTML = `
        <div class="state-card error">
          <p><strong>Nepodarilo sa načítať <code>data.json</code>.</strong></p>
          <p>${escapeHtml(err.message)}</p>
          <p>Ak súbor ešte neexistuje, spusti najprv <code>python scrape_panels.py</code>, prípadne otvor web cez lokálny HTTP server (napr. <code>python3 -m http.server</code>).</p>
        </div>
      `;
    }
  }

  init();
})();
