const API = "";  // same origin; change to "http://localhost:8000" for local dev

// ──────────────────────────────────────────────
// Tab navigation
// ──────────────────────────────────────────────
document.querySelectorAll(".tab-btn").forEach(btn => {
  btn.addEventListener("click", () => {
    const target = btn.dataset.tab;
    document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
    document.querySelectorAll(".tab-content").forEach(c => c.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById(`tab-${target}`).classList.add("active");

    if (target === "feed") loadFeed();
    if (target === "sources") loadSources();
    if (target === "report") loadReport();
  });
});

// ──────────────────────────────────────────────
// Helpers
// ──────────────────────────────────────────────
async function apiFetch(path) {
  const r = await fetch(API + path);
  if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
  return r.json();
}

async function apiPost(path, body) {
  const r = await fetch(API + path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) {
    const err = await r.json().catch(() => ({}));
    throw new Error(err.detail || r.statusText);
  }
  return r.json();
}

async function apiDelete(path) {
  const r = await fetch(API + path, { method: "DELETE" });
  if (!r.ok) throw new Error(r.statusText);
}

const PLATFORM_EMOJI = {
  youtube: "▶️", telegram: "✈️", twitter: "🐦", instagram: "📸", tiktok: "🎵",
};

function fmt(n) {
  if (n == null) return "—";
  if (n >= 1_000_000) return (n / 1_000_000).toFixed(1) + "M";
  if (n >= 1_000) return (n / 1_000).toFixed(1) + "K";
  return String(n);
}

function timeAgo(dateStr) {
  if (!dateStr) return "";
  const diff = (Date.now() - new Date(dateStr)) / 1000;
  if (diff < 60) return "только что";
  if (diff < 3600) return `${Math.floor(diff / 60)} мин. назад`;
  if (diff < 86400) return `${Math.floor(diff / 3600)} ч. назад`;
  return `${Math.floor(diff / 86400)} д. назад`;
}

// ──────────────────────────────────────────────
// DASHBOARD
// ──────────────────────────────────────────────
let sentimentChart, topicsChart, activityChart;

async function loadDashboard() {
  try {
    const [stats, topics, sentiment] = await Promise.all([
      apiFetch("/api/analytics/stats"),
      apiFetch("/api/analytics/topics"),
      apiFetch("/api/analytics/sentiment"),
    ]);

    renderStatCards(stats);
    renderSentimentChart(stats);
    renderTopicsChart(topics);
    renderActivityChart(sentiment);

    document.getElementById("lastUpdated").textContent =
      "Обновлено: " + new Date().toLocaleTimeString("ru-RU");
  } catch (e) {
    console.error(e);
  }
}

function renderStatCards(stats) {
  const grid = document.getElementById("statsGrid");
  grid.innerHTML = stats.map(s => `
    <div class="stat-card">
      <span class="platform-badge">${PLATFORM_EMOJI[s.platform] || ""} ${s.platform}</span>
      <span class="stat-value">${fmt(s.total_posts)}</span>
      <span class="stat-label">постов за 7 дней</span>
      <span class="stat-sub">👁 ${fmt(s.total_views)} &nbsp;❤️ ${fmt(s.total_likes)}</span>
      <span class="stat-sub">💬 ${fmt(s.total_comments)} &nbsp;🔁 ${fmt(s.total_shares)}</span>
      ${s.avg_sentiment_score != null ? `<span class="stat-sub">Тональность: ${s.avg_sentiment_score > 0.1 ? "😊" : s.avg_sentiment_score < -0.1 ? "😞" : "😐"} ${s.avg_sentiment_score.toFixed(2)}</span>` : ""}
    </div>
  `).join("");
}

function renderSentimentChart(stats) {
  const labels = stats.map(s => s.platform);
  const scores = stats.map(s => s.avg_sentiment_score ?? 0);
  const colors = scores.map(v => v > 0.1 ? "#22c55e" : v < -0.1 ? "#ef4444" : "#eab308");

  if (sentimentChart) sentimentChart.destroy();
  sentimentChart = new Chart(document.getElementById("sentimentChart"), {
    type: "bar",
    data: {
      labels,
      datasets: [{
        label: "Средняя тональность",
        data: scores,
        backgroundColor: colors,
        borderRadius: 6,
      }],
    },
    options: {
      responsive: true,
      scales: {
        y: { min: -1, max: 1, grid: { color: "#2d3148" }, ticks: { color: "#8892a4" } },
        x: { grid: { display: false }, ticks: { color: "#8892a4" } },
      },
      plugins: { legend: { display: false } },
    },
  });
}

function renderTopicsChart(topics) {
  const top = topics.slice(0, 10);
  if (topicsChart) topicsChart.destroy();
  topicsChart = new Chart(document.getElementById("topicsChart"), {
    type: "bar",
    data: {
      labels: top.map(t => t.topic),
      datasets: [{
        label: "Упоминания",
        data: top.map(t => t.count),
        backgroundColor: "#6c63ff",
        borderRadius: 6,
      }],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      scales: {
        x: { grid: { color: "#2d3148" }, ticks: { color: "#8892a4" } },
        y: { grid: { display: false }, ticks: { color: "#8892a4" } },
      },
      plugins: { legend: { display: false } },
    },
  });
}

function renderActivityChart(sentimentData) {
  // Group by date, count posts
  const counts = {};
  sentimentData.forEach(p => {
    if (!p.date) return;
    counts[p.date] = (counts[p.date] || 0) + 1;
  });
  const labels = Object.keys(counts).sort();
  const values = labels.map(d => counts[d]);

  if (activityChart) activityChart.destroy();
  activityChart = new Chart(document.getElementById("activityChart"), {
    type: "line",
    data: {
      labels,
      datasets: [{
        label: "Постов",
        data: values,
        borderColor: "#6c63ff",
        backgroundColor: "#6c63ff22",
        fill: true,
        tension: 0.4,
        pointRadius: 3,
      }],
    },
    options: {
      responsive: true,
      scales: {
        x: { grid: { color: "#2d3148" }, ticks: { color: "#8892a4" } },
        y: { grid: { color: "#2d3148" }, ticks: { color: "#8892a4" } },
      },
      plugins: { legend: { display: false } },
    },
  });
}

// ──────────────────────────────────────────────
// FEED
// ──────────────────────────────────────────────
async function loadFeed() {
  const platform = document.getElementById("feedPlatformFilter").value;
  const url = `/api/posts?limit=50${platform ? "&platform=" + platform : ""}`;
  const container = document.getElementById("feedList");
  container.innerHTML = "<p class='loading'>Загрузка…</p>";

  try {
    const posts = await apiFetch(url);
    if (!posts.length) {
      container.innerHTML = "<p class='loading'>Постов пока нет</p>";
      return;
    }
    container.innerHTML = posts.map(renderPost).join("");
  } catch (e) {
    container.innerHTML = `<p class='error'>Ошибка: ${e.message}</p>`;
  }
}

function renderPost(p) {
  const emoji = PLATFORM_EMOJI[p.platform] || "🌐";
  const sentiment = p.sentiment
    ? `<span class="sentiment-badge sentiment-${p.sentiment}">${p.sentiment}</span>`
    : "";
  const topics = (p.topics || []).map(t => `<span class="topic-tag">${t}</span>`).join("");
  const summary = p.summary ? `<div class="post-summary">💡 ${p.summary}</div>` : "";

  return `
    <div class="post-card">
      <div class="post-platform-icon platform-${p.platform}">${emoji}</div>
      <div>
        <div class="post-meta">
          <span class="post-handle">${p.platform}</span>
          <span class="post-date">${timeAgo(p.published_at)}</span>
          ${sentiment}
        </div>
        ${p.title ? `<div class="post-title">${escHtml(p.title)}</div>` : ""}
        <div class="post-body">${escHtml(p.body || "")}</div>
        ${summary}
        <div class="topics-list">${topics}</div>
      </div>
      <div class="post-stats">
        <span class="post-stat">👁 <span>${fmt(p.views)}</span></span>
        <span class="post-stat">❤️ <span>${fmt(p.likes)}</span></span>
        <span class="post-stat">💬 <span>${fmt(p.comments)}</span></span>
        <span class="post-stat">🔁 <span>${fmt(p.shares)}</span></span>
        ${p.url ? `<a href="${p.url}" target="_blank" class="btn btn-sm">Открыть</a>` : ""}
      </div>
    </div>
  `;
}

function escHtml(s) {
  return (s || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

// ──────────────────────────────────────────────
// SOURCES
// ──────────────────────────────────────────────
async function loadSources() {
  const container = document.getElementById("sourcesList");
  container.innerHTML = "<p class='loading'>Загрузка…</p>";
  try {
    const sources = await apiFetch("/api/sources/");
    if (!sources.length) {
      container.innerHTML = "<p class='loading'>Источников пока нет. Добавьте первый выше.</p>";
      return;
    }
    container.innerHTML = sources.map(s => `
      <div class="source-row ${s.active ? "" : "source-inactive"}">
        <span class="platform-badge">${PLATFORM_EMOJI[s.platform] || ""} ${s.platform}</span>
        <span class="source-name">${escHtml(s.display_name || s.handle)}</span>
        <span class="source-handle">${escHtml(s.handle)}</span>
        <button class="btn btn-sm" onclick="toggleSource(${s.id})">${s.active ? "Пауза" : "Включить"}</button>
        <button class="btn btn-danger" onclick="removeSource(${s.id})">Удалить</button>
      </div>
    `).join("");
  } catch (e) {
    container.innerHTML = `<p class='error'>Ошибка: ${e.message}</p>`;
  }
}

async function addSource() {
  const platform = document.getElementById("newPlatform").value;
  const handle = document.getElementById("newHandle").value.trim();
  const display_name = document.getElementById("newName").value.trim() || null;
  if (!handle) { alert("Введите handle"); return; }
  try {
    await apiPost("/api/sources/", { platform, handle, display_name });
    document.getElementById("newHandle").value = "";
    document.getElementById("newName").value = "";
    await loadSources();
  } catch (e) {
    alert("Ошибка: " + e.message);
  }
}

async function removeSource(id) {
  if (!confirm("Удалить источник и все его посты?")) return;
  await apiDelete(`/api/sources/${id}`);
  await loadSources();
}

async function toggleSource(id) {
  await fetch(`${API}/api/sources/${id}/toggle`, { method: "PATCH" });
  await loadSources();
}

// ──────────────────────────────────────────────
// LLM REPORT
// ──────────────────────────────────────────────
async function loadReport() {
  const container = document.getElementById("reportContainer");
  container.innerHTML = "<p class='loading'>Загрузка последнего отчёта…</p>";
  try {
    const r = await apiFetch("/api/analytics/reports/latest");
    const sb = r.sentiment_breakdown || {};
    container.innerHTML = `
      <h3>Ежедневный LLM-отчёт</h3>
      <div class="report-meta">
        Сформирован: ${new Date(r.generated_at).toLocaleString("ru-RU")} &nbsp;|&nbsp;
        Период: ${r.window_start ? new Date(r.window_start).toLocaleDateString("ru-RU") : "—"}
        – ${r.window_end ? new Date(r.window_end).toLocaleDateString("ru-RU") : "—"} &nbsp;|&nbsp;
        Модель: ${r.model_used || "—"}
      </div>
      <p class="report-narrative">${escHtml(r.narrative || "Нарратив отсутствует")}</p>
      <h4 style="margin-bottom:12px">Топ тем</h4>
      <div class="report-topics">
        ${(r.top_topics || []).map(t =>
          `<div class="report-topic">${escHtml(t.topic)} <span class="count">${t.count}</span></div>`
        ).join("")}
      </div>
      <h4 style="margin-bottom:12px">Тональность</h4>
      <div class="sentiment-row">
        <span class="sentiment-pill sentiment-positive">😊 Позитив: ${sb.positive || 0}</span>
        <span class="sentiment-pill sentiment-neutral">😐 Нейтраль: ${sb.neutral || 0}</span>
        <span class="sentiment-pill sentiment-negative">😞 Негатив: ${sb.negative || 0}</span>
      </div>
    `;
  } catch (e) {
    container.innerHTML = `<p class='loading'>Отчёт ещё не сформирован. Дождитесь первого запуска планировщика (07:00 UTC) или добавьте источники и запустите scheduler вручную.</p>`;
  }
}

// ──────────────────────────────────────────────
// Init
// ──────────────────────────────────────────────
loadDashboard();
setInterval(loadDashboard, 5 * 60 * 1000);  // auto-refresh every 5 min
