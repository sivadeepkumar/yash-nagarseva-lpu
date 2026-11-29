// Shared helpers for the citizen portal.
const NS = {
  getToken() { try { return localStorage.getItem("ns_token"); } catch { return NS._mem; } },
  setToken(t) { NS._mem = t; try { localStorage.setItem("ns_token", t); } catch {} },
  clearToken() { NS._mem = null; try { localStorage.removeItem("ns_token"); } catch {} },
  async api(path, opts = {}) {
    const headers = opts.headers || {};
    const t = NS.getToken();
    if (t) headers["Authorization"] = "Bearer " + t;
    const res = await fetch(path, { ...opts, headers });
    let data = null;
    try { data = await res.json(); } catch {}
    if (!res.ok) {
      if (res.status === 401) { NS.clearToken(); }
      const msg = (data && (typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail))) || res.statusText;
      throw Object.assign(new Error(msg), { status: res.status });
    }
    return data;
  },
  show(el, msg, kind = "err") { el.className = "alert " + kind; el.textContent = msg; el.classList.remove("hidden"); },
  hide(el) { el.classList.add("hidden"); },
  esc(s) { return String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); },
  CATEGORY_LABELS: {
    pothole_road_damage: "Pothole / road damage", garbage_pile: "Garbage pile", dead_animal: "Dead animal",
    blocked_drain: "Blocked drain", sewage_overflow: "Sewage overflow", waterlogging: "Waterlogging",
    streetlight_fault: "Streetlight fault", open_wire: "Open electric wire", no_water: "No water supply",
    pipe_leak: "Water pipe leak", dirty_water: "Dirty water", unclear: "Needs human review",
  },
  STATUS_LABELS: {
    REGISTERED: "Registered", UNDER_REVIEW: "Being checked", ASSIGNED: "Worker assigned", IN_PROGRESS: "Work started",
    RESOLVED: "Fixed", REJECTED: "Not accepted", REOPENED: "Reopened", CLOSED: "Closed",
  },
  ROUTING_TEXT: {
    AUTO_ASSIGNED: "Sent directly to the department.",
    NEEDS_TRIAGE: "An officer will check it first and send it to the right department.",
    LINKED_DUPLICATE: "This problem was already reported nearby. We linked your report to it.",
    MANUALLY_ASSIGNED: "An officer checked it and sent it to the right department.",
    TRANSFERRED: "Moved to the right department.",
  },
  async requireLogin() {
    if (!NS.getToken()) { location.href = "/verify"; return null; }
    try { return await NS.api("/api/me"); } catch { location.href = "/verify"; return null; }
  },
  logout() { NS.clearToken(); location.href = "/"; },
};
