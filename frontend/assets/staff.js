// Shared helpers for staff pages (admin, field worker, triage, central). Uses the httpOnly cookie.
const ST = {
  async api(path, opts = {}) {
    const headers = { "X-Requested-With": "nagarseva", ...(opts.headers || {}) };
    if (opts.json !== undefined) { headers["Content-Type"] = "application/json"; opts.body = JSON.stringify(opts.json); }
    const res = await fetch(path, { ...opts, headers, credentials: "same-origin" });
    let data = null;
    try { data = await res.json(); } catch {}
    if (res.status === 401 && !path.endsWith("/login")) { location.href = "/staff"; throw new Error("Please log in."); }
    if (!res.ok) {
      const msg = (data && (typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail))) || res.statusText;
      throw Object.assign(new Error(msg), { status: res.status });
    }
    return data;
  },
  esc: s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])),
  ROLE_LABEL: { DEPT_ADMIN: "Department admin", FIELD_WORKER: "Field worker", TRIAGE_OFFICER: "Triage desk", CENTRAL_ADMIN: "Central admin" },
  STATUS_LABEL: { REGISTERED: "New", UNDER_REVIEW: "Under review", ASSIGNED: "Assigned", IN_PROGRESS: "In progress",
    RESOLVED: "Resolved", REJECTED: "Rejected", REOPENED: "Reopened", CLOSED: "Closed" },
  NOTIF_LABEL: { new_complaint: "New complaint", triage_assigned: "Sent by triage desk", transfer_in: "Transferred to you",
    reopened: "Reopened by citizen", transfer_request: "Transfer request", transfer_denied: "Transfer denied" },
  ago(iso) {
    const m = Math.round((Date.now() - new Date(iso)) / 60000);
    if (m < 60) return `${Math.max(m, 0)} min`;
    const h = Math.round(m / 60); if (h < 48) return `${h} h`;
    return `${Math.round(h / 24)} d`;
  },
  slaLeft(iso, open) {
    if (!iso || !open) return { text: "—", late: false };
    const h = (new Date(iso) - Date.now()) / 3600000;
    if (h < 0) return { text: `Overdue ${ST.span(-h)}`, late: true };
    return { text: `${ST.span(h)} left`, late: false };
  },
  span(h) { return h < 1 ? `${Math.round(h * 60)} min` : h < 48 ? `${Math.round(h)} h` : `${Math.round(h / 24)} d`; },
  when: iso => iso ? new Date(iso).toLocaleString([], { dateStyle: "medium", timeStyle: "short" }) : "—",
  async logout() { try { await ST.api("/api/staff/logout", { method: "POST" }); } catch {} location.href = "/staff"; },
  zoom(src) {
    const z = document.createElement("div"); z.className = "zoom";
    z.innerHTML = `<img src="${ST.esc(src)}" alt="photo, enlarged">`; z.onclick = () => z.remove();
    document.body.append(z);
  },
};
