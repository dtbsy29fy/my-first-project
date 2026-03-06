const API = "/api/cards";

// ---- State ----
let cards = [];
let editingId = null;

// ---- DOM refs ----
const searchInput   = document.getElementById("search");
const cardsGrid     = document.getElementById("cards-grid");
const countBadge    = document.getElementById("count-badge");
const fileInput     = document.getElementById("file-input");
const uploadArea    = document.getElementById("upload-area");
const modal         = document.getElementById("edit-modal");
const loadingEl     = document.getElementById("loading");
const toastEl       = document.getElementById("toast");

// ---- Toast ----
function showToast(msg, type = "success") {
  toastEl.textContent = msg;
  toastEl.className = `toast ${type} show`;
  setTimeout(() => toastEl.classList.remove("show"), 3000);
}

// ---- Loading ----
function setLoading(on) {
  loadingEl.classList.toggle("open", on);
}

// ---- Fetch helpers ----
async function apiFetch(url, opts = {}) {
  const res = await fetch(url, opts);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ error: res.statusText }));
    throw new Error(err.error || res.statusText);
  }
  return res.json();
}

// ---- Load cards ----
async function loadCards(search = "") {
  const url = search ? `${API}?search=${encodeURIComponent(search)}` : API;
  cards = await apiFetch(url);
  renderCards();
}

// ---- Render ----
function field(icon, value, isLink = false) {
  if (!value) return "";
  const content = isLink
    ? `<a href="${value}" target="_blank" rel="noopener">${value}</a>`
    : escHtml(value);
  return `<div class="card-field">
    <span class="icon">${icon}</span>
    <span>${content}</span>
  </div>`;
}

function escHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function renderCards() {
  countBadge.textContent = cards.length;
  if (!cards.length) {
    cardsGrid.innerHTML = `
      <div class="empty-state" style="grid-column:1/-1">
        <div class="icon">📇</div>
        <h3>名刺がまだありません</h3>
        <p>上のエリアに名刺画像をドラッグ＆ドロップしてください</p>
      </div>`;
    return;
  }
  cardsGrid.innerHTML = cards.map(c => `
    <div class="card" data-id="${c.id}">
      <div class="card-name">${escHtml(c.name || "（氏名なし）")}</div>
      ${c.title ? `<div class="card-title">${escHtml(c.title)}</div>` : ""}
      ${c.company ? `<div class="card-company">${escHtml(c.company)}</div>` : ""}
      <div class="card-fields">
        ${field("✉", c.email)}
        ${field("📞", c.phone)}
        ${field("🌐", c.website, true)}
        ${field("📍", c.address)}
      </div>
      <div class="card-date">登録: ${c.created_at ? c.created_at.slice(0, 10) : ""}</div>
      <div class="card-actions">
        <button class="btn btn-ghost btn-sm" onclick="openEdit(${c.id})">✏️ 編集</button>
        <button class="btn btn-danger btn-sm" onclick="deleteCard(${c.id})">🗑 削除</button>
      </div>
    </div>
  `).join("");
}

// ---- Upload ----
uploadArea.addEventListener("click", () => fileInput.click());

uploadArea.addEventListener("dragover", e => {
  e.preventDefault();
  uploadArea.classList.add("dragover");
});
uploadArea.addEventListener("dragleave", () => uploadArea.classList.remove("dragover"));
uploadArea.addEventListener("drop", e => {
  e.preventDefault();
  uploadArea.classList.remove("dragover");
  const file = e.dataTransfer.files[0];
  if (file) uploadFile(file);
});

fileInput.addEventListener("change", () => {
  if (fileInput.files[0]) uploadFile(fileInput.files[0]);
  fileInput.value = "";
});

async function uploadFile(file) {
  const allowed = ["image/jpeg", "image/png", "image/gif", "image/webp"];
  if (!allowed.includes(file.type)) {
    showToast("対応形式: JPG / PNG / GIF / WebP", "error");
    return;
  }
  setLoading(true);
  try {
    const formData = new FormData();
    formData.append("image", file);
    const card = await apiFetch(API, { method: "POST", body: formData });
    cards.unshift(card);
    renderCards();
    showToast("名刺を読み取りました！");
  } catch (e) {
    showToast(e.message, "error");
  } finally {
    setLoading(false);
  }
}

// ---- Edit modal ----
function openEdit(id) {
  const card = cards.find(c => c.id === id);
  if (!card) return;
  editingId = id;
  document.getElementById("modal-title").textContent = "名刺を編集";
  ["name","company","title","email","phone","address","website","notes"].forEach(k => {
    document.getElementById(`field-${k}`).value = card[k] || "";
  });
  modal.classList.add("open");
}

function closeModal() {
  modal.classList.remove("open");
  editingId = null;
}

document.getElementById("modal-cancel").addEventListener("click", closeModal);
modal.addEventListener("click", e => { if (e.target === modal) closeModal(); });

document.getElementById("modal-save").addEventListener("click", async () => {
  if (!editingId) return;
  const data = {};
  ["name","company","title","email","phone","address","website","notes"].forEach(k => {
    data[k] = document.getElementById(`field-${k}`).value;
  });
  setLoading(true);
  try {
    const updated = await apiFetch(`${API}/${editingId}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    const idx = cards.findIndex(c => c.id === editingId);
    if (idx !== -1) cards[idx] = updated;
    renderCards();
    closeModal();
    showToast("保存しました");
  } catch (e) {
    showToast(e.message, "error");
  } finally {
    setLoading(false);
  }
});

// ---- Delete ----
async function deleteCard(id) {
  if (!confirm("この名刺を削除してよいですか？")) return;
  setLoading(true);
  try {
    await apiFetch(`${API}/${id}`, { method: "DELETE" });
    cards = cards.filter(c => c.id !== id);
    renderCards();
    showToast("削除しました");
  } catch (e) {
    showToast(e.message, "error");
  } finally {
    setLoading(false);
  }
}

// ---- Search ----
let searchTimer;
searchInput.addEventListener("input", () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => loadCards(searchInput.value.trim()), 300);
});

// ---- Export CSV ----
document.getElementById("btn-export").addEventListener("click", () => {
  window.location.href = `${API}/export/csv`;
});

// ---- Init ----
loadCards();
