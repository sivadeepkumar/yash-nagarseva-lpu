// Department portal: list + detail + actions. The server decides what each user may do
// (detail.allowed_actions); this page only shows those buttons.
const $ = id => document.getElementById(id);
const S = { me: null, meta: null, tab: null, rows: [], sel: null, detail: null, map: null };
const E = ST.esc;

const TABS = {
  DEPT_ADMIN: [["new", "New"], ["review", "Under review"], ["assigned", "Assigned"], ["in_progress", "In progress"],
    ["overdue", "Overdue"], ["resolved", "Resolved"], ["rejected", "Rejected"], ["duplicates", "Linked reports"]],
  FIELD_WORKER: [["assigned", "My jobs"], ["in_progress", "In progress"], ["resolved", "Done"]],
  TRIAGE_OFFICER: [["new", "Needs a department"], ["transfers", "Transfer requests"], ["rejected", "Rejected"], ["all", "All"]],
  CENTRAL_ADMIN: [["open", "Open"], ["overdue", "Overdue"], ["transfers", "Transfer requests"], ["resolved", "Resolved"],
    ["rejected", "Rejected"], ["duplicates", "Linked reports"], ["all", "All"]],
};
const LEAD = {
  DEPT_ADMIN: "Check each new complaint, assign a field worker, and close it with an 'after' photo.",
  FIELD_WORKER: "Jobs assigned to you. Start work on site, then upload an 'after' photo when it's fixed.",
  TRIAGE_OFFICER: "Complaints the AI was not sure about. Pick the right problem type to send it to one department.",
  CENTRAL_ADMIN: "All departments (read-only). You can approve or deny transfer requests.",
};

function show(msg, kind = "err") {
  const inPanel = !$("panel").classList.contains("hidden") && $("pmsg");
  const m = inPanel ? $("pmsg") : $("msg");
  m.className = "alert " + kind; m.textContent = msg;
  if (inPanel) $("panel").scrollTop = 0;
}
function hideMsg() { $("msg").className = "alert hidden"; if ($("pmsg")) $("pmsg").className = "alert hidden"; }

async function boot() {
  try { S.me = await ST.api("/api/staff/me"); S.meta = await ST.api("/api/staff/meta"); } catch { return; }
  const me = S.me;
  $("desk").innerHTML = `<b>${E(me.display_name)}</b> · ${E(ST.ROLE_LABEL[me.role])} · ${E(me.department_name)}`;
  $("title").textContent = me.role === "FIELD_WORKER" ? "My jobs" : me.role === "TRIAGE_OFFICER" ? "Triage desk"
    : me.role === "CENTRAL_ADMIN" ? "All complaints" : me.department_name;
  $("lead").textContent = LEAD[me.role];
  if (innerWidth <= 640) $("lead").textContent = `${me.display_name}: ${LEAD[me.role]}`;
  $("centralLink").classList.toggle("hidden", me.role !== "CENTRAL_ADMIN");
  $("bell").classList.toggle("hidden", !["DEPT_ADMIN", "TRIAGE_OFFICER"].includes(me.role));
  $("logout").onclick = e => { e.preventDefault(); ST.logout(); };
  $("bell").onclick = toggleNotifs;
  document.addEventListener("click", e => { if (!e.target.closest("#notifPop,#bell")) $("notifPop").classList.add("hidden"); });

  const tabs = TABS[me.role];
  const params = new URLSearchParams(location.search), want = params.get("tab"), open = params.get("open");
  $("tabs").innerHTML = tabs.map(([k, l]) => `<button role="tab" data-tab="${k}">${E(l)}</button>`).join("");
  $("tabs").onclick = e => { const b = e.target.closest("button[data-tab]"); if (b) setTab(b.dataset.tab); };
  await setTab(tabs.some(t => t[0] === want) ? want : tabs[0][0]);
  if (open) openDetail(open);
  refreshTop();
  setInterval(() => { refreshTop(); if (!S.busy) loadList(true); }, 30000);
}

async function refreshTop() {
  try {
    const k = await ST.api("/api/staff/kpis");
    const tiles = [["New", k.new], ["Overdue", k.overdue], ["Assigned / in progress", k.in_progress], ["Resolved today", k.resolved_today]];
    $("kpis").innerHTML = tiles.map(([l, v]) => `<div class="kpi"><small>${l}</small><b>${v}</b></div>`).join("");
    if (!$("bell").classList.contains("hidden")) {
      const n = await ST.api("/api/staff/notifications");
      $("unread").textContent = n.unread;
      S.notifs = n.items;
    }
  } catch {}
}

function toggleNotifs() {
  const pop = $("notifPop");
  if (!pop.classList.contains("hidden")) return pop.classList.add("hidden");
  const items = S.notifs || [];
  pop.innerHTML = items.length ? items.map(n => `<a href="#" data-id="${E(n.complaint_id)}" class="${n.read ? "" : "unread"}">
      ${E(ST.NOTIF_LABEL[n.type] || n.type)} · ${E(n.complaint_id)}<small>${ST.when(n.created_at)}</small></a>`).join("")
    : `<p class="muted" style="padding:10px">No alerts yet.</p>`;
  pop.onclick = e => { const a = e.target.closest("a[data-id]"); if (a) { e.preventDefault(); pop.classList.add("hidden"); openDetail(a.dataset.id); } };
  pop.classList.remove("hidden");
}

async function setTab(tab) {
  S.tab = tab;
  [...$("tabs").children].forEach(b => b.classList.toggle("on", b.dataset.tab === tab));
  history.replaceState(null, "", `?tab=${tab}`);
  await loadList();
}

async function loadList(quiet = false) {
  if (!quiet) $("list").innerHTML = `<div class="empty">Loading…</div>`;
  try {
    if (S.tab === "transfers") { S.rows = await ST.api("/api/staff/transfers"); return renderTransfers(); }
    S.rows = await ST.api(`/api/staff/complaints?tab=${S.tab}`);
    renderList();
  } catch (e) { show(e.message); }
}

function renderList() {
  const rows = S.rows;
  if (!rows.length) { $("list").innerHTML = `<div class="empty">Nothing here right now.</div>`; return; }
  const showStatus = ["overdue", "open", "all", "duplicates", "resolved"].includes(S.tab);
  const showDept = S.me.role === "CENTRAL_ADMIN";
  $("list").innerHTML = `<table class="grid"><thead><tr>
      <th>ID</th><th>Problem (AI)</th><th class="hide-sm">Ward</th><th>Severity</th><th class="hide-sm">Reports</th>
      <th>Age / time left</th>${showStatus ? "<th>Status</th>" : ""}${showDept ? "<th>Dept</th>" : ""}<th class="hide-sm">Worker</th>
    </tr></thead><tbody>${rows.map(r => {
      const open = !["RESOLVED", "REJECTED", "CLOSED"].includes(r.status) && !r.is_duplicate;
      const sla = ST.slaLeft(r.sla_deadline, open);
      return `<tr data-id="${E(r.complaint_id)}" class="${S.sel === r.complaint_id ? "sel" : ""}">
        <td class="id">${E(r.complaint_id)}${r.is_duplicate ? `<br><span class="muted">→ ${E(r.master_complaint_id)}</span>` : ""}</td>
        <td>${E(r.category_label)} <span class="muted">${Math.round(r.confidence * 100)}%</span>
            ${r.legitimacy && r.legitimacy !== "GREEN" ? ` <span class="legit ${E(r.legitimacy)}">${E(r.legitimacy)}</span>` : ""}
            <span class="sum"><br><span class="muted" style="font-size:13px">${E(r.ai_summary || "")}</span></span></td>
        <td class="hide-sm">${E(r.ward || "—")}</td>
        <td><span class="sev ${E(r.severity)}">${E(r.severity)}</span></td>
        <td class="hide-sm">${r.reporter_count > 1 ? `<b>${r.reporter_count}</b>` : 1}</td>
        <td>${ST.ago(r.created_at)}<br><span class="${sla.late ? "late" : "muted"}">${E(sla.text)}</span></td>
        ${showStatus ? `<td><span class="chip ${E(r.status)}">${E(ST.STATUS_LABEL[r.status] || r.status)}</span></td>` : ""}
        ${showDept ? `<td>${E(r.department)}</td>` : ""}
        <td class="hide-sm">${E(r.assigned_to || "—")}</td></tr>`;
    }).join("")}</tbody></table>`;
  $("list").querySelector("tbody").onclick = e => { const tr = e.target.closest("tr[data-id]"); if (tr) openDetail(tr.dataset.id); };
}

function renderTransfers() {
  const rows = S.rows;
  if (!rows.length) { $("list").innerHTML = `<div class="empty">No transfer requests waiting.</div>`; return; }
  $("list").innerHTML = rows.map(t => `<div class="card" data-tid="${t.id}">
      <div class="list-item" style="cursor:default">
        <div><h3>${E(t.complaint_id)} · ${E(t.category_label || "")}</h3>
          <div class="hint">${E(t.from_name)} → <b>${E(t.to_name)}</b> · asked by ${E(t.requested_by)} · ${ST.when(t.created_at)}</div></div>
        <button class="ghost small" data-open="${E(t.complaint_id)}">Open</button>
      </div>
      <p style="margin:10px 0 6px">“${E(t.reason)}”</p>
      <input type="text" placeholder="Note (optional)" data-note maxlength="300">
      <div class="row" style="margin-top:8px"><button class="ok small" data-approve>Approve transfer</button>
        <button class="warn small" data-deny>Deny</button></div></div>`).join("");
  $("list").onclick = async e => {
    const card = e.target.closest("[data-tid]"); if (!card) return;
    if (e.target.dataset.open) return openDetail(e.target.dataset.open);
    const approve = e.target.hasAttribute("data-approve"), deny = e.target.hasAttribute("data-deny");
    if (!approve && !deny) return;
    e.target.disabled = true;
    try {
      await ST.api(`/api/staff/transfers/${card.dataset.tid}/${approve ? "approve" : "deny"}`,
        { method: "POST", json: { note: card.querySelector("[data-note]").value } });
      show(approve ? "Transfer approved. The new department has been told." : "Transfer denied. The department has been told.", "ok");
      loadList(); refreshTop();
    } catch (err) { show(err.message); e.target.disabled = false; }
  };
}

// ------------------------------------------------------------------ detail panel
async function openDetail(id) {
  hideMsg();
  S.sel = id;
  document.querySelectorAll("tr.sel").forEach(tr => tr.classList.remove("sel"));
  document.querySelector(`tr[data-id="${CSS.escape(id)}"]`)?.classList.add("sel");
  $("split").classList.remove("solo");
  const p = $("panel"); p.classList.remove("hidden");
  p.innerHTML = `<p class="muted">Loading ${E(id)}…</p>`;
  try { S.detail = await ST.api(`/api/staff/complaints/${encodeURIComponent(id)}`); renderDetail(); refreshTop(); }
  catch (e) { p.innerHTML = `<button class="close" onclick="closeDetail()">×</button><div class="alert err">${E(e.message)}</div>`; }
}

function closeDetail() {
  S.sel = null; S.detail = null;
  $("panel").classList.add("hidden"); $("split").classList.add("solo");
  document.querySelectorAll("tr.sel").forEach(tr => tr.classList.remove("sel"));
}

function check(label, ok) { return `<li class="${ok === true ? "" : ok === false ? "bad" : "unk"}">${E(label)}</li>`; }

function renderDetail() {
  const d = S.detail, m = d.metadata, c = m.classification, f = m.ai_flags || {}, cit = m.citizen;
  const open = !["RESOLVED", "REJECTED", "CLOSED"].includes(d.status) && !d.is_duplicate;
  const sla = ST.slaLeft(d.sla_deadline, open);
  const imgSrc = i => `/api/staff/complaints/${encodeURIComponent(d.complaint_id)}/images/${encodeURIComponent(i.image_id)}`;
  const before = d.images.filter(i => i.kind !== "after"), after = d.images.filter(i => i.kind === "after");
  const rev = m.review || {};
  $("panel").innerHTML = `
    <button class="close" onclick="closeDetail()" aria-label="Close">×</button>
    <h2>${E(d.complaint_id)}</h2>
    <p style="margin:6px 0 0"><span class="chip ${E(d.status)}">${E(ST.STATUS_LABEL[d.status] || d.status)}</span>
      <span class="sev ${E(d.severity)}">${E(d.severity)}</span>
      ${d.reporter_count > 1 ? `<span class="chip">${d.reporter_count} reporters</span>` : ""}
      <span class="${sla.late ? "late" : "muted"}" style="font-size:14px">${E(sla.text)}</span></p>
    <div id="pmsg" class="alert hidden" role="status"></div>
    ${d.is_duplicate ? `<div class="alert demo">Linked report. It follows <b>${E(d.master_complaint_id)}</b>; act on that complaint.</div>` : ""}

    <h3>Citizen's photos</h3>
    <div class="gallery">${before.map(i => `<figure><img src="${imgSrc(i)}" alt="citizen photo" data-zoom></figure>`).join("")}</div>
    ${after.length ? `<h3>After photo</h3><div class="gallery">${after.map(i => `<figure class="after"><img src="${imgSrc(i)}" alt="after photo" data-zoom><figcaption>by ${E(i.uploaded_by)}</figcaption></figure>`).join("")}</div>` : ""}

    <h3>What the citizen wrote</h3>
    <p style="margin:0">${E(d.description)}</p>
    ${d.landmark ? `<p class="hint">Landmark: ${E(d.landmark)}</p>` : ""}

    <h3>Where</h3>
    <div id="miniMap"></div>
    <p class="hint">${d.latitude.toFixed(5)}, ${d.longitude.toFixed(5)}${d.ward ? " · " + E(d.ward) : ""} ·
      <a href="https://www.openstreetmap.org/?mlat=${d.latitude}&mlon=${d.longitude}#map=18/${d.latitude}/${d.longitude}" target="_blank" rel="noopener">Open map</a></p>

    <h3>AI result</h3>
    <div class="result-grid">
      <div><small>Problem</small><b>${E(d.category_label)}</b> (${Math.round(d.confidence * 100)}%)</div>
      <div><small>AI suggested</small><b>${E(c.department_name || c.department)}</b></div>
      <div><small>Summary</small>${E(m.complaint.ai_summary || "—")}</div>
      <div><small>Why this severity</small>${E(c.severity_reason || "—")}</div>
    </div>
    ${(c.danger_signals || []).length ? `<div class="alert err">Danger: ${E(c.danger_signals.join(", "))}</div>` : ""}
    <p class="hint">Routing: ${E(m.routing.routing_reason || d.routing_status)} · Model: ${E(c.model || c.ai_source)}</p>

    <h3>Photo checks <span class="legit ${E(f.legitimacy_level)}">${E(f.legitimacy_level || "?")}</span></h3>
    <ul class="checks">
      ${check("Civic problem", f.is_civic_issue)} ${check("Photo matches text", f.photo_matches_text)}
      ${check("Photo not reused", !f.reused_photo)} ${check("Not a screenshot", f.looks_like_screenshot == null ? null : !f.looks_like_screenshot)}
      ${check("Not blurry", !f.too_blurry)} ${check("Not too dark", !f.too_dark)}
    </ul>
    ${(f.notes || []).length ? `<p class="hint">${E(f.notes.join(" · "))}</p>` : ""}
    <p class="hint">AI only helps. You decide if the complaint is genuine.</p>

    <h3>Citizen</h3>
    <p style="margin:0"><span class="badge">${cit.aadhaar_verified ? (cit.google_verified ? "Verified ✓ (Google + Aadhaar)" : "Verified ✓ (OTP + Aadhaar)") : "Not verified"}</span> ${E(cit.citizen_ref)} · ${E(cit.email_masked || cit.mobile_masked || "")}</p>

    ${actionsHtml(d)}

    ${d.nearby_open.length ? `<h3>Open complaints nearby</h3><ul class="mini-list">${d.nearby_open.map(n => `<li>
        <span><b>${E(n.complaint_id)}</b> · ${E(n.category_label)} · ${Math.round(n.distance_m)} m
        ${n.same_category ? `<span class="chip">same problem</span>` : ""}</span>
        ${d.allowed_actions.includes("link_duplicate") && (S.me.role === "TRIAGE_OFFICER" || n.department === d.department)
          ? `<button class="ghost small" data-link="${E(n.complaint_id)}">Link as duplicate</button>` : ""}</li>`).join("")}</ul>` : ""}
    ${d.linked_reports.length ? `<h3>Linked reports (${d.linked_reports.length})</h3><ul class="mini-list">${d.linked_reports.map(l => `<li>
        <span><b>${E(l.complaint_id)}</b> · ${E(l.description.slice(0, 80))}</span><span class="muted">${ST.ago(l.created_at)}</span></li>`).join("")}</ul>` : ""}
    ${d.transfers.length ? `<h3>Transfer requests</h3><ul class="mini-list">${d.transfers.map(t => `<li>
        <span>${E(t.from)} → ${E(t.to)}: “${E(t.reason)}”</span><span class="chip">${E(t.status)}</span></li>`).join("")}</ul>` : ""}
    ${rev.verdict ? `<h3>Review</h3><p style="margin:0">${E(rev.verdict)} by ${E(rev.reviewed_by || "")}${rev.reason ? ": " + E(rev.reason) : ""}
      ${rev.assigned_worker ? `<br>Worker: ${E(rev.assigned_worker)}` : ""}${rev.resolution_note ? `<br>Fix: ${E(rev.resolution_note)}` : ""}</p>
      ${(rev.after_photo_notes || []).length ? `<div class="alert demo">After photo: ${E(rev.after_photo_notes.join(" · "))}</div>` : ""}` : ""}

    <h3>History</h3>
    <ul class="timeline">${d.history.map(h => `<li><b>${E(ST.STATUS_LABEL[h.status] || h.status)}</b> · ${E(h.actor)}
      <small>${ST.when(h.at)}${h.note ? " · " + E(h.note) : ""}</small></li>`).join("")}</ul>

    <details style="margin-top:14px"><summary class="hint" style="cursor:pointer">Metadata JSON</summary>
      <pre class="json">${E(JSON.stringify(m, null, 2))}</pre></details>`;

  const p = $("panel");
  p.querySelectorAll("[data-zoom]").forEach(img => img.onclick = () => ST.zoom(img.src));
  p.querySelectorAll("[data-link]").forEach(b => b.onclick = () =>
    doAction("link-duplicate", { master_complaint_id: b.dataset.link }, "Linked as a duplicate. The citizen will follow the original."));
  bindActions();
  drawMap(d);
}

function workerOptions(d, placeholder) {
  return `<option value="">${E(placeholder)}</option>` +
    d.workers.map(w => `<option value="${E(w.username)}">${E(w.display_name)}</option>`).join("");
}

function actionsHtml(d) {
  const a = new Set(d.allowed_actions);
  if (!a.size) return "";
  const parts = [];
  if (a.has("triage_assign")) {
    const byDept = {};
    S.meta.categories.forEach(c => (byDept[c.department] ||= []).push(c));
    parts.push(`<div class="act"><label for="tCat">Right problem type → department</label>
      <select id="tCat"><option value="">Choose…</option>${Object.entries(byDept).map(([dep, cs]) =>
        `<optgroup label="${E(S.meta.departments.find(x => x.code === dep)?.name || dep)}">${cs.map(c =>
          `<option value="${E(c.code)}" ${c.code === d.category ? "selected" : ""}>${E(c.label)}</option>`).join("")}</optgroup>`).join("")}</select>
      <input id="tNote" type="text" placeholder="Note (optional)" maxlength="300" style="margin-top:8px">
      <button class="ok small" id="aTriage" style="margin-top:8px">Send to department</button></div>`);
  }
  if (a.has("mark_genuine")) parts.push(`<div class="act"><label for="gWorker">Genuine → assign a field worker</label>
      <select id="gWorker">${workerOptions(d, "Assign later")}</select>
      <input id="gNote" type="text" placeholder="Note (optional)" maxlength="300" style="margin-top:8px">
      <button class="ok small" id="aGenuine" style="margin-top:8px">Mark genuine</button></div>`);
  if (a.has("assign")) parts.push(`<div class="act"><label for="aWorker">${d.assigned_to ? "Re-assign field worker" : "Assign field worker"}</label>
      <div class="row"><select id="aWorker">${workerOptions(d, "Choose a worker")}</select>
      <button class="secondary small" id="aAssign" style="flex:0 0 auto">Assign</button></div></div>`);
  if (a.has("start")) parts.push(`<div class="act"><button class="secondary small" id="aStart">Start work on site</button></div>`);
  if (a.has("resolve")) parts.push(`<div class="act"><label for="rPhoto">Mark resolved: 'after' photo from the site</label>
      <input id="rPhoto" type="file" accept="image/jpeg,image/png,image/webp" capture="environment">
      <textarea id="rNote" placeholder="What was done? e.g. Pothole filled and levelled" style="min-height:70px;margin-top:8px"></textarea>
      <button class="ok small" id="aResolve" style="margin-top:8px">Mark resolved</button></div>`);
  if (a.has("reject")) parts.push(`<div class="act"><label for="xReason">Not genuine → reject (the citizen sees this reason)</label>
      <textarea id="xReason" placeholder="e.g. The photo shows a private compound, not a public road" style="min-height:60px"></textarea>
      <button class="warn small" id="aReject" style="margin-top:8px">Reject</button></div>`);
  if (a.has("request_transfer")) parts.push(`<div class="act"><label for="tDept">Wrong department? Ask to transfer</label>
      <select id="tDept"><option value="">Choose department…</option>${S.meta.real_departments.filter(x => x !== d.department)
        .map(x => `<option value="${E(x)}">${E(S.meta.departments.find(y => y.code === x).name)}</option>`).join("")}</select>
      <input id="tReason" type="text" placeholder="Reason" maxlength="300" style="margin-top:8px">
      <button class="ghost small" id="aTransfer" style="margin-top:8px">Request transfer</button>
      <p class="hint">The triage desk approves transfers. It stays with you until then.</p></div>`);
  return `<h3>Actions</h3><div class="actions">${parts.join("")}</div>`;
}

function bindActions() {
  const on = (id, fn) => { const el = $(id); if (el) el.onclick = fn; };
  on("aTriage", () => doAction("triage-assign", { category: $("tCat").value, note: $("tNote").value },
    "Sent. Only that department has been notified.", true));
  on("aGenuine", () => doAction("genuine", { worker: $("gWorker").value || null, note: $("gNote").value }, "Marked genuine."));
  on("aAssign", () => doAction("assign", { worker: $("aWorker").value }, "Field worker assigned."));
  on("aStart", () => doAction("start", {}, "Work started."));
  on("aReject", () => doAction("reject", { reason: $("xReason").value }, "Rejected. The citizen will see your reason."));
  on("aTransfer", () => doAction("transfer-request", { to_department: $("tDept").value, reason: $("tReason").value },
    "Transfer requested. The triage desk will decide."));
  on("aResolve", resolveAction);
}

async function doAction(path, body, okMsg, leaves = false) {
  const d = S.detail;
  S.busy = true;
  try {
    await ST.api(`/api/staff/complaints/${encodeURIComponent(d.complaint_id)}/${path}`,
      { method: "POST", json: { version: d.version, ...body } });
    if (leaves) closeDetail(); else await openDetail(d.complaint_id);
    show(okMsg, "ok");
    loadList(true); refreshTop();
  } catch (e) { actionError(e); }
  finally { S.busy = false; }
}

async function resolveAction() {
  const d = S.detail, file = $("rPhoto").files[0];
  if (!file) return show("Add the 'after' photo first.");
  const fd = new FormData();
  fd.append("version", d.version); fd.append("note", $("rNote").value); fd.append("photo", file);
  const b = $("aResolve"); b.disabled = true; b.textContent = "Uploading…";
  try {
    await ST.api(`/api/staff/complaints/${encodeURIComponent(d.complaint_id)}/resolve`, { method: "POST", body: fd });
    await openDetail(d.complaint_id); loadList(true); refreshTop();
    show("Marked resolved. The citizen has been told and can reopen within " + S.meta.reopen_window_days + " days.", "ok");
  } catch (e) { actionError(e); b.disabled = false; b.textContent = "Mark resolved"; }
}

function actionError(e) {
  if (e.status === 409 && /someone else/.test(e.message)) {
    openDetail(S.detail.complaint_id).then(() => show(e.message + " (reloaded)")); loadList(true);
  } else show(e.message);
}

function drawMap(d) {
  if (S.map) { S.map.remove(); S.map = null; }
  S.map = L.map("miniMap", { zoomControl: false, attributionControl: true }).setView([d.latitude, d.longitude], 17);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "© OpenStreetMap" }).addTo(S.map);
  L.marker([d.latitude, d.longitude]).addTo(S.map);
}

boot();
