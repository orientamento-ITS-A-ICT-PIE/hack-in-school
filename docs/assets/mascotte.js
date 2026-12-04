/* ==========================================================================
   ITS ACADEMY ICT PIEMONTE — GENERATORI MASCOTTE & UTILITY CONDIVISE
   Condiviso tra gm.html (monitor regia), notebook.html e pagine sfida
   ========================================================================== */

const TEAM_COLORS = [
  "#49E2B2", // Verde Menta ITS
  "#1E7DD3", // Blu Elettrico ITS
  "#E82888", // Magenta ITS
  "#00F5D4", // Ciano Neon
  "#FF9E00", // Ambra Cyber
  "#9D4EDD", // Viola DedSec
  "#80ED99", // Lime Digitale
  "#4CC9F0", // Azzurro Ghiaccio
  "#FF5D8F", // Rosa Corallo
  "#FFD166", // Giallo Oro
  "#3A86FF", // Blu Cobalto
  "#2EC4B6"  // Turchese
];

function getTeamColor(teamId) {
  const id = Math.max(1, Number(teamId) || 1);
  return TEAM_COLORS[(id - 1) % TEAM_COLORS.length];
}

function escapeHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

/**
 * Normalizzazione canonica identica al backend (Game.gs) e al generatore Python:
 * NFKD senza diacritici -> MAIUSCOLO -> solo [A-Z0-9 _-] -> spazi singoli -> trim.
 */
function normalizzaRisposta(raw) {
  return String(raw || "")
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .toUpperCase()                       // PRIMA maiuscolo...
    .replace(/[^A-Z0-9\s\-_]/g, "")       // ...POI filtro: identico a tools/partita/normalizza.py e Game.gs
    .replace(/\s+/g, " ")
    .trim();
}

function buildTeamAvatarSVG(teamId, mainColor) {
  const id = Number(teamId) || 1;
  const color = mainColor || getTeamColor(id);
  const hatType = id % 10;
  const eyeType = Math.floor(id / 10) % 3;
  const legType = id % 2;
  const accentColor = TEAM_COLORS[(id * 5 + 3) % TEAM_COLORS.length];

  const hats = [
    "",
    `<rect x="6" y="0" width="3" height="2" fill="${accentColor}"/><rect x="7" y="2" width="1" height="2" fill="#fff"/>`,
    `<rect x="3" y="1" width="2" height="3" fill="${accentColor}"/><rect x="10" y="1" width="2" height="3" fill="${accentColor}"/>`,
    `<rect x="4" y="1" width="7" height="2" fill="#ffd166"/><rect x="4" y="0" width="1" height="1" fill="#ffd166"/><rect x="7" y="0" width="1" height="1" fill="#ffd166"/><rect x="10" y="0" width="1" height="1" fill="#ffd166"/>`,
    `<rect x="3" y="2" width="10" height="2" fill="${accentColor}"/><rect x="4" y="1" width="6" height="1" fill="${accentColor}"/>`,
    `<rect x="6" y="0" width="3" height="4" fill="${accentColor}"/>`,
    `<rect x="2" y="1" width="2" height="2" fill="#ff5d8f"/><rect x="3" y="3" width="1" height="1" fill="#ff5d8f"/><rect x="11" y="1" width="2" height="2" fill="#ff5d8f"/><rect x="11" y="3" width="1" height="1" fill="#ff5d8f"/>`,
    `<rect x="3" y="2" width="9" height="1" fill="#fff"/><rect x="5" y="0" width="5" height="2" fill="#fff"/>`,
    `<rect x="4" y="2" width="7" height="2" fill="${accentColor}"/><rect x="2" y="3" width="2" height="3" fill="#fff"/><rect x="11" y="3" width="2" height="3" fill="#fff"/>`,
    `<rect x="5" y="1" width="5" height="3" fill="${accentColor}"/><rect x="7" y="0" width="1" height="1" fill="#ffd166"/>`
  ];

  const eyes = [
    `<rect x="4" y="6" width="2" height="3" fill="#000"/><rect x="9" y="6" width="2" height="3" fill="#000"/>`,
    `<rect x="3" y="6" width="9" height="2" fill="#000"/><rect x="4" y="6" width="3" height="1" fill="#fff"/><rect x="9" y="6" width="2" height="1" fill="#fff"/>`,
    `<rect x="4" y="6" width="2" height="2" fill="#000"/><rect x="9" y="7" width="2" height="2" fill="#000"/>`
  ];

  const legs = legType === 0
    ? `<rect x="4" y="12" width="2" height="2" fill="${color}"/><rect x="9" y="12" width="2" height="2" fill="${color}"/>`
    : `<rect x="3" y="12" width="2" height="2" fill="${color}"/><rect x="6" y="12" width="3" height="2" fill="${color}"/><rect x="10" y="12" width="2" height="2" fill="${color}"/>`;

  return `
    <svg class="pixel-avatar" viewBox="0 0 15 14" xmlns="http://www.w3.org/2000/svg" shape-rendering="crispEdges">
      ${hats[hatType]}
      <rect x="2" y="4" width="11" height="8" fill="${color}"/>
      <g class="avatar-arms">
        <rect x="0" y="6" width="2" height="4" fill="${color}"/>
        <rect x="13" y="6" width="2" height="4" fill="${color}"/>
      </g>
      <g class="avatar-eyes">
        ${eyes[eyeType]}
      </g>
      ${legs}
    </svg>
  `;
}