const $ = (s, el = document) => el.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let current = null, timer = null;

function tab(name) {
  document.querySelectorAll(".tab").forEach(t => t.classList.add("hidden"));
  $("#tab-" + name).classList.remove("hidden");
  document.querySelectorAll("nav button").forEach(b => b.classList.toggle("active", b.dataset.tab === name));
  if (name === "projects") loadProjects();
  if (name === "settings") loadSettings();
}
document.querySelectorAll("nav button").forEach(b => b.onclick = () => tab(b.dataset.tab));

function providerHtml(p) {
  return Object.entries(p).map(([k, v]) =>
    `<div class="prov"><span>${esc(k)}</span><b class="${v.available ? "on" : "off"}">${v.available ? "HAZIR" : "yok"}</b></div>
     ${v.available ? "" : `<div class="muted">${esc(v.reason)}</div>`}`).join("");
}

async function loadStatus() {
  const r = await fetch("/api/status").then(r => r.json());
  const real = ["user_library", "pexels", "pixabay", "wikimedia", "comfyui_video"].some(k => r.providers[k]?.available);
  $("#providers-mini").innerHTML = `<h2>Görüntü kaynakları</h2>${providerHtml(r.providers)}` +
    (real ? "" : `<div class="warn">Şu anda gerçek görüntü kaynağı yok. Film <b>TASLAK</b> kartlarla üretilir.
      Ayarlar'dan ücretsiz Pexels/Pixabay anahtarı ekleyin, ComfyUI'yi çalıştırın veya library/footage klasörüne kendi videolarınızı koyun.</div>`);
  return r;
}

$("#brief").onsubmit = async e => {
  e.preventDefault();
  const fd = new FormData(e.target);
  fd.set("budget", "0");
  const btn = $("button[type=submit]", e.target);
  btn.disabled = true; btn.textContent = "Başlatılıyor…";
  const r = await fetch("/api/projects", {method: "POST", body: fd});
  btn.disabled = false; btn.textContent = "REKLAM FİLMİ ÜRET";
  if (!r.ok) { alert((await r.json()).detail || "Hata"); return; }
  const {id} = await r.json();
  tab("projects"); openProject(id);
};

async function loadProjects() {
  const list = await fetch("/api/projects").then(r => r.json());
  $("#plist").innerHTML = list.map(p => `<li data-id="${esc(p.id)}" class="${p.id === current ? "sel" : ""}">
     <b>${esc(p.brand || "-")}</b> <small>${esc(p.id)} · ${esc(p.status)}</small></li>`).join("") || "<li class='muted'>Henüz proje yok</li>";
  document.querySelectorAll("#plist li[data-id]").forEach(li => li.onclick = () => openProject(li.dataset.id));
}

function openProject(id) {
  current = id; clearInterval(timer);
  refresh(); timer = setInterval(refresh, 2500);
  loadProjects();
}

async function refresh() {
  if (!current) return;
  const s = await fetch(`/api/projects/${encodeURIComponent(current)}`).then(r => r.json());
  const stages = Object.entries(s.stages);
  const done = stages.filter(([, v]) => v.status === "done").length;
  const base = `/api/projects/${encodeURIComponent(current)}/files/`;
  const outs = s.outputs || [];
  const video = outs.includes("final_linkedin_16x9.mp4");
  const q = s.quality_status;
  $("#pdetail").innerHTML = `
    <h2>${esc(s.brief?.brand)} · ${esc(s.id)} ${q ? `<span class="badge ${esc(q)}">${esc(q)}</span>` : ""}</h2>
    <div class="bar"><i style="width:${Math.round(done / stages.length * 100)}%"></i></div>
    <p class="muted">${done}/${stages.length} aşama · durum: ${esc(s.status)} ${s.running ? "· çalışıyor" : ""}</p>
    ${q === "DRAFT" ? `<div class="warn">TASLAK: Bazı sahnelerde gerçek görüntü kaynağı yoktu ve etiketli yer tutucular kullanıldı. Yayınlamayın.</div>` : ""}
    ${q === "NEEDS_REVIEW" ? `<div class="warn">Bazı sahneler kalite eşiğinin altında veya doğrulanamadı - yayından önce izleyip onaylayın.</div>` : ""}
    ${video ? `<video controls src="${base}final_linkedin_16x9.mp4?t=${Date.now() / 60000 | 0}"></video>` : ""}
    <div class="files">${outs.map(f => `<a href="${base}${encodeURIComponent(f)}" target="_blank">${esc(f)}</a>`).join("")}</div>
    <div class="stages">${stages.map(([k, v]) => `<div class="stage ${esc(v.status)}"><span>${esc(v.label)}</span><small>${esc(v.status)}</small></div>`).join("")}</div>
    ${(s.warnings || []).length ? `<details open><summary>Uyarılar (${s.warnings.length})</summary><div class="log">${s.warnings.map(w => `<div class="warning">${esc(w)}</div>`).join("")}</div></details>` : ""}
    <details><summary>Günlük</summary><div class="log">${(s.log || []).slice(-80).map(l => `<div class="${esc(l.level)}">${esc(l.t.slice(11, 19))} ${esc(l.msg)}</div>`).join("")}</div></details>
    <p>${!s.running && s.status !== "done" ? `<button class="primary" onclick="resume()">Kaldığı yerden devam et</button>` : ""}
       ${!s.running && s.status === "done" ? `<button onclick="resume('footage')">Sahneleri yeniden üret</button> <button onclick="resume('edit')">Yeniden render</button>` : ""}</p>`;
  if (!s.running && (s.status === "done" || s.status === "failed")) clearInterval(timer);
}

async function resume(from) {
  await fetch(`/api/projects/${encodeURIComponent(current)}/resume${from ? `?redo_from=${from}` : ""}`, {method: "POST"});
  openProject(current);
}

async function loadSettings() {
  const r = await loadStatus();
  const f = $("#settings");
  for (const [k, v] of Object.entries(r.settings)) {
    const el = f.elements[k]; if (!el) continue;
    if (el.type === "checkbox") el.checked = !!v; else el.value = v;
  }
  $("#providers").innerHTML = providerHtml(r.providers);
  fetch("/api/hardware").then(r => r.json()).then(h => $("#hw").textContent = JSON.stringify(h, null, 2));
}

$("#settings").onsubmit = async e => {
  e.preventDefault();
  const f = e.target, body = {};
  for (const el of f.elements) {
    if (!el.name) continue;
    body[el.name] = el.type === "checkbox" ? el.checked : (el.type === "number" ? Number(el.value) : el.value);
  }
  await fetch("/api/settings", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)});
  loadSettings(); loadStatus();
};

tab("new"); loadStatus();
