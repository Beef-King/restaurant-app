// ---- Data ----
// DISHES comes from your database (see templates/index.html, which embeds it as
// `window.DISHES` before this script loads) — no more hardcoded array here.
// Each dish's `img` is whatever photo URL is set in the admin panel; dishes without
// a photo fall back to a generated color gradient so cards still look intentional.
const DISHES = window.DISHES || [];

const PALETTE = [
  ["#FF6A2E", "#B32410"], ["#3B6B45", "#12261A"], ["#1E6B6B", "#0B2626"],
  ["#5A4326", "#1E160B"], ["#8A2A5E", "#320F22"], ["#B08A1F", "#3D2F0A"],
  ["#2F4B33", "#16281B"], ["#6B2A1E", "#26100B"],
];
DISHES.forEach((d, i) => {
  if (!d.img) {
    const [from, to] = PALETTE[i % PALETTE.length];
    d.from = from;
    d.to = to;
  }
});

// Categories are generated from whatever's actually in the menu, so a new
// category typed into the admin panel just shows up here automatically.
const CATS = ["All", ...Array.from(new Set(DISHES.map(d => d.cat))).sort()];

// Feature dishes with real photos in the slideshow; if none have photos yet
// (e.g. a brand-new menu), fall back to the first few dishes anyway so the
// homepage isn't broken while photos are still being added.
const dishesWithPhotos = DISHES.filter(d => d.img);
const SLIDE_DISHES = (dishesWithPhotos.length ? dishesWithPhotos : DISHES).slice(0, 6);
const SLIDE_DURATION = 4800;

// Delivery settings come from config.py via the page (see index.html).
const DELIVERY = window.DELIVERY || { areas: [], fee: 0 };

const naira = n => `₦${n.toLocaleString()}`;
const byId = id => document.getElementById(id);
const dishStyle = d => d.img
  ? `background-image:url('${d.img}')`
  : `background:linear-gradient(160deg, ${d.from}, ${d.to})`;

// ---- State ----
let currentPage = "home";
let activeCat = "All";
const cart = {}; // { dishId: qty }

// ---- Routing ----
// Nav links in the shared header are real <a href="/#menu"> etc. so they still work
// as plain navigation from other pages (reservations, admin). On the homepage itself,
// app.js is loaded, so clicks are intercepted to switch sections instantly instead of
// reloading the page.
function goto(page) {
  currentPage = page;
  document.querySelectorAll(".page").forEach(el => el.hidden = true);
  byId(`page-${page}`).hidden = false;
  document.querySelectorAll(".nv-link[data-goto], .mob a[data-goto]").forEach(el => {
    el.classList.toggle("on", el.dataset.goto === page);
  });

  const mobMenu = byId("mobMenu");
  const burger = byId("burgerBtn");
  if (mobMenu) mobMenu.classList.remove("open");
  if (burger) burger.classList.remove("open");

  if (page === "order") renderOrder();

  const newHash = page === "home" ? " " : `#${page}`;
  history.replaceState(null, "", window.location.pathname + newHash.trim());

  window.scrollTo({ top: 0, behavior: "instant" in window ? "instant" : "auto" });
}

document.querySelectorAll("[data-goto]").forEach(el => {
  el.addEventListener("click", e => {
    e.preventDefault();
    goto(el.dataset.goto);
  });
});

// ---- Slideshow ----
let slideIndex = 0;
let slideTimer = null;
let paused = false;

function renderSlide() {
  const s = SLIDE_DISHES[slideIndex];
  const hero = byId("hero");
  hero.style.background = s.img ? "" : `linear-gradient(135deg, ${s.from}, ${s.to})`;

  const oldPhoto = hero.querySelector(".hero-photo");
  if (oldPhoto) oldPhoto.remove();
  if (s.img) {
    const img = document.createElement("img");
    img.src = s.img;
    img.alt = s.name;
    img.className = "hero-photo";
    hero.insertBefore(img, hero.firstChild);
  }

  const h1 = byId("heroName");
  h1.textContent = s.name;
  h1.style.animation = "none";
  void h1.offsetWidth; // restart animation
  h1.style.animation = "";

  byId("heroSub").textContent = `${s.desc} — ${naira(s.price)}`;

  document.querySelectorAll(".hbar").forEach((bar, idx) => {
    bar.classList.toggle("on", idx === slideIndex);
    bar.innerHTML = "";
    if (idx === slideIndex && !paused) {
      const fill = document.createElement("span");
      fill.className = "hbar-fill";
      fill.style.animationDuration = `${SLIDE_DURATION}ms`;
      bar.appendChild(fill);
    }
  });
}

function nextSlide() {
  slideIndex = (slideIndex + 1) % SLIDE_DISHES.length;
  renderSlide();
}

function scheduleSlide() {
  clearTimeout(slideTimer);
  if (!paused) slideTimer = setTimeout(() => { nextSlide(); scheduleSlide(); }, SLIDE_DURATION);
}

function initSlideshow() {
  // No menu items yet (e.g. brand-new site before the admin has added dishes) —
  // show a friendly static hero instead of an empty/broken slideshow.
  if (SLIDE_DISHES.length === 0) {
    byId("heroName").textContent = "Calabar Special Restaurant";
    byId("heroSub").textContent = "South-South Nigerian cooking in the heart of Surulere.";
    return;
  }

  const progress = byId("heroProgress");
  SLIDE_DISHES.forEach((s, idx) => {
    const bar = document.createElement("button");
    bar.className = "hbar";
    bar.setAttribute("aria-label", s.name);
    bar.addEventListener("click", () => { slideIndex = idx; renderSlide(); scheduleSlide(); });
    progress.appendChild(bar);
  });

  const hero = byId("hero");
  hero.addEventListener("mouseenter", () => { paused = true; renderSlide(); });
  hero.addEventListener("mouseleave", () => { paused = false; renderSlide(); scheduleSlide(); });

  renderSlide();
  scheduleSlide();
}

// ---- Menu ----
function renderTabs() {
  const tabs = byId("tabs");
  tabs.innerHTML = "";
  CATS.forEach(cat => {
    const btn = document.createElement("button");
    btn.className = `tab ${cat === activeCat ? "on" : ""}`;
    btn.textContent = cat;
    btn.addEventListener("click", () => { activeCat = cat; renderTabs(); renderMenuGrid(); });
    tabs.appendChild(btn);
  });
}

function renderMenuGrid() {
  const grid = byId("menuGrid");
  grid.innerHTML = "";
  const list = activeCat === "All" ? DISHES : DISHES.filter(d => d.cat === activeCat);

  if (list.length === 0) {
    grid.innerHTML = `<p class="empty">Menu items coming soon — check back shortly!</p>`;
    return;
  }

  list.forEach(d => {
    const card = document.createElement("div");
    card.className = "dish";
    card.innerHTML = `
      <div class="dish-art" style="${dishStyle(d)}"></div>
      <div class="dish-body">
        <div class="dish-top"><h3>${d.name}</h3><span>${naira(d.price)}</span></div>
        <p>${d.desc}</p>
        <button class="add" data-id="${d.id}">Add to order</button>
      </div>`;
    grid.appendChild(card);
  });
  grid.querySelectorAll(".add").forEach(btn => {
    btn.addEventListener("click", () => addToCart(btn.dataset.id));
  });
}

function addToCart(id) {
  cart[id] = (cart[id] || 0) + 1;
  updateNavBadge();
  const btn = document.querySelector(`.add[data-id="${id}"]`);
  if (btn) btn.textContent = `Added (${cart[id]}) — add another`;
}

function updateNavBadge() {
  const count = Object.values(cart).reduce((s, n) => s + n, 0);
  const badge = byId("navBadge");
  if (count > 0) { badge.hidden = false; badge.textContent = count; }
  else badge.hidden = true;
}

// ---- Order ----
function setQty(id, qty) {
  cart[id] = Math.max(0, qty);
  if (cart[id] === 0) delete cart[id];
  updateNavBadge();
  renderOrder();
}

function renderOrder() {
  const items = Object.entries(cart)
    .map(([id, qty]) => ({ ...DISHES.find(d => d.id === id), qty }))
    .filter(i => i.qty > 0);

  byId("confirmMsg").hidden = true;
  byId("emptyMsg").hidden = items.length !== 0;
  byId("orderGrid").hidden = items.length === 0;
  if (items.length === 0) return;

  const cartList = byId("cartList");
  cartList.innerHTML = "";
  let total = 0;
  items.forEach(i => {
    total += i.price * i.qty;
    const row = document.createElement("div");
    row.className = "cart-row";
    row.innerHTML = `
      <div><h4>${i.name}</h4><span class="fade">${naira(i.price)} each</span></div>
      <div class="qty">
        <button data-id="${i.id}" data-delta="-1">−</button>
        <span>${i.qty}</span>
        <button data-id="${i.id}" data-delta="1">+</button>
      </div>
      <span class="line-total">${naira(i.price * i.qty)}</span>`;
    cartList.appendChild(row);
  });
  [["Subtotal", total], ["Delivery", DELIVERY.fee]].forEach(([label, amount]) => {
    const row = document.createElement("div");
    row.className = "cart-sub";
    row.innerHTML = `<span>${label}</span><span>${naira(amount)}</span>`;
    cartList.appendChild(row);
  });
  const totalRow = document.createElement("div");
  totalRow.className = "cart-total";
  totalRow.innerHTML = `<span>Total</span><span>${naira(total + DELIVERY.fee)}</span>`;
  cartList.appendChild(totalRow);

  cartList.querySelectorAll("button[data-delta]").forEach(btn => {
    btn.addEventListener("click", () => {
      const id = btn.dataset.id;
      const delta = parseInt(btn.dataset.delta, 10);
      setQty(id, (cart[id] || 0) + delta);
    });
  });

  checkFormValid();
}

function checkFormValid() {
  const items = Object.keys(cart).length > 0;
  const name = byId("fName").value.trim();
  const phone = byId("fPhone").value.trim();
  const area = byId("fArea").value;
  const address = byId("fAddress").value.trim();
  byId("placeBtn").disabled = !(items && name && phone && area && address);
  const subtotal = Object.entries(cart).reduce((s, [id, qty]) => s + DISHES.find(d => d.id === id).price * qty, 0);
  byId("placeBtn").textContent = items
    ? `Place Order — ${naira(subtotal + DELIVERY.fee)}`
    : "Place Order";
}

["fName", "fPhone", "fArea", "fAddress"].forEach(id => {
  byId(id).addEventListener("input", checkFormValid);
});

function showOrderError(message) {
  const el = byId("orderError");
  if (!el) { alert(message); return; }
  el.textContent = message;
  el.hidden = false;
}

function clearOrderError() {
  const el = byId("orderError");
  if (el) el.hidden = true;
}

byId("orderForm").addEventListener("submit", e => {
  e.preventDefault();
  if (byId("placeBtn").disabled) return;

  clearOrderError();
  const name = byId("fName").value.trim();
  const phone = byId("fPhone").value.trim();
  const delivery_area = byId("fArea").value;
  const address = byId("fAddress").value.trim();
  const notes = byId("fNotes").value.trim();

  byId("placeBtn").disabled = true;
  const originalLabel = byId("placeBtn").textContent;
  byId("placeBtn").textContent = "Placing order…";

  fetch("/api/orders", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ items: cart, name, phone, delivery_area, address, notes }),
  })
    .then(res => res.json().then(data => ({ ok: res.ok, data })))
    .then(({ ok, data }) => {
      if (!ok) {
        showOrderError(data.error || "Something went wrong placing your order. Please try again.");
        byId("placeBtn").disabled = false;
        byId("placeBtn").textContent = originalLabel;
        return;
      }

      byId("confirmText").textContent =
        `Thanks, ${name.split(" ")[0]} — Calabar Special will call ${phone} to confirm your order. You pay when it arrives.`;
      byId("orderGrid").hidden = true;
      byId("emptyMsg").hidden = true;
      byId("confirmMsg").hidden = false;
      byId("cartList").innerHTML = "";
      byId("placeBtn").textContent = "Place Order";
      window.scrollTo({ top: 0 });

      Object.keys(cart).forEach(k => delete cart[k]);
      updateNavBadge();
      byId("orderForm").reset();
    })
    .catch(() => {
      showOrderError("Network error — please check your connection and try again.");
      byId("placeBtn").disabled = false;
      byId("placeBtn").textContent = originalLabel;
    });
});

// ---- Init ----
DELIVERY.areas.forEach(area => {
  const opt = document.createElement("option");
  opt.value = area;
  opt.textContent = area;
  byId("fArea").appendChild(opt);
});

initSlideshow();
renderTabs();
renderMenuGrid();

const initialHash = window.location.hash.replace("#", "");
goto(["menu", "order"].includes(initialHash) ? initialHash : "home");
