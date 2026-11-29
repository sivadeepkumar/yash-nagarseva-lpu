// Everything here reflects how the platform actually works (see backend/app/departments.py and CLAUDE.md).
// Keep it in sync when categories, departments or rules change.

export const LINKS = {
  report: "/verify",
  track: "/track",
  staff: "/staff",
};

export const CATEGORIES = [
  "Pothole / road damage",
  "Garbage pile",
  "Dead animal",
  "Blocked drain",
  "Sewage overflow",
  "Waterlogging",
  "Streetlight fault",
  "Open electric wire",
  "No water supply",
  "Water pipe leak",
  "Dirty water",
];

export const DEPARTMENTS = [
  { code: "ROADS", name: "Roads & Public Works" },
  { code: "SANITATION", name: "Sanitation & Solid Waste" },
  { code: "DRAINAGE", name: "Drainage & Sewerage" },
  { code: "ELECTRICAL", name: "Electrical / Street Lighting" },
  { code: "WATER_SUPPLY", name: "Water Supply" },
];

export const STATES = {
  reported: { label: "Reported", color: "#F2683A" },
  tracking: { label: "In progress", color: "#1B4DDB" },
  resolved: { label: "Resolved", color: "#5DB33A" },
} as const;
