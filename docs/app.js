const state = {
  data: null,
  category: "Todas",
  query: "",
};

const grid = document.getElementById("grid");
const pills = document.getElementById("pills");
const search = document.getElementById("search");
const count = document.getElementById("count");
const detail = document.getElementById("detail");
const detailBody = document.getElementById("detail-body");
const lightbox = document.getElementById("lightbox");
const lightboxImg = document.getElementById("lightbox-img");

function matches(item) {
  const hay = [
    item.title,
    item.tool,
    item.version,
    item.category,
    item.metric,
    item.takeaway,
    item.limitation,
    item.license,
  ].join(" ").toLowerCase();
  const catOk = state.category === "Todas" || item.category === state.category;
  const q = state.query.trim().toLowerCase();
  return catOk && (!q || hay.includes(q));
}

function renderPills() {
  pills.innerHTML = "";
  state.data.categories.forEach((cat) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "pill" + (cat === state.category ? " active" : "");
    btn.textContent = cat;
    btn.addEventListener("click", () => {
      state.category = cat;
      renderPills();
      renderCards();
    });
    pills.appendChild(btn);
  });
}

function card(item) {
  const el = document.createElement("article");
  el.className = "card";
  el.innerHTML = `
    <img class="thumb" src="${item.chart}" alt="Gráfica de ${item.title}">
    <div class="card-body">
      <div class="meta">
        <span class="tag">${item.category}</span>
        <span class="tag">${item.license}</span>
      </div>
      <h3>${item.title}</h3>
      <div class="metric">${item.metric}</div>
      <div class="metric-label">${item.metricLabel}</div>
      <p class="takeaway">${item.takeaway}</p>
      <p class="limit"><strong>Limitación:</strong> ${item.limitation}</p>
      <div class="card-actions">
        <button class="btn primary" type="button" data-open="${item.slug}">Ver detalle</button>
        <a class="btn" href="${item.github}">Carpeta</a>
      </div>
    </div>
  `;
  el.querySelector(".thumb").addEventListener("click", () => openLightbox(item.chart, `Gráfica de ${item.title}`));
  el.querySelector("[data-open]").addEventListener("click", () => openDetail(item));
  return el;
}

function renderCards() {
  const items = state.data.benchmarks.filter(matches);
  grid.innerHTML = "";
  items.forEach((item) => grid.appendChild(card(item)));
  count.textContent = items.length === 1 ? "1 prueba visible" : `${items.length} pruebas visibles`;
}

function openDetail(item) {
  const extras = (item.extraImages || [])
    .map((img) => `<img src="${img.src}" alt="${img.alt}" data-full="${img.src}">`)
    .join("");
  const rows = item.metrics
    .map(([k, v]) => `<tr><th>${k}</th><td>${v}</td></tr>`)
    .join("");
  const limits = item.limitations.map((x) => `<li>${x}</li>`).join("");
  detailBody.innerHTML = `
    <p class="eyebrow">${item.category}</p>
    <h2>${item.title}</h2>
    <p class="metric">${item.metric}</p>
    <p class="metric-label">${item.version} · ${item.license}</p>
    <p>${item.takeaway}</p>
    <div class="detail-images">
      <img src="${item.chart}" alt="Gráfica de ${item.title}" data-full="${item.chart}">
      <img src="${item.terminal}" alt="Consola de ${item.title}" data-full="${item.terminal}">
      ${extras}
    </div>
    <h3>Métricas verificadas</h3>
    <div class="table-wrap"><table>${rows}</table></div>
    <h3>Limitaciones</h3>
    <ul>${limits}</ul>
    <div class="links">
      <a class="btn" href="${item.github}">Carpeta en GitHub</a>
      <a class="btn" href="${item.readme}">README</a>
      <a class="btn" href="${item.scripts}">Scripts</a>
    </div>
  `;
  detailBody.querySelectorAll("img").forEach((img) => {
    img.addEventListener("click", () => openLightbox(img.dataset.full, img.alt));
  });
  detail.showModal();
}

function openLightbox(src, alt) {
  lightboxImg.src = src;
  lightboxImg.alt = alt;
  lightboxImg.hidden = false;
  if (!lightbox.open) lightbox.showModal();
}

function closeLightbox() {
  if (lightbox.open) lightbox.close();
  lightboxImg.removeAttribute("src");
  lightboxImg.hidden = true;
}

search.addEventListener("input", () => {
  state.query = search.value;
  renderCards();
});

lightbox.addEventListener("click", (ev) => {
  if (ev.target === lightbox || ev.target.classList.contains("lightbox-close")) closeLightbox();
});

lightbox.addEventListener("cancel", (ev) => {
  ev.preventDefault();
  closeLightbox();
});

async function boot() {
  const res = await fetch("data/benchmarks.json");
  if (!res.ok) throw new Error("No se pudo cargar data/benchmarks.json");
  state.data = await res.json();
  renderPills();
  renderCards();
}

boot().catch((err) => {
  count.textContent = "No se pudieron cargar las pruebas.";
  console.error(err);
});
