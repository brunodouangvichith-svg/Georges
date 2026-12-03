// Aides d'affichage partagées du tableau, de la carte et du bandeau CAC 40.

// « Industrie / Matériaux » -> « Industrie » ; « Assurance » reste tel quel.
export const mainSector = (sector) => (sector ? sector.split(" / ")[0].trim() : "Autre");

// Palette sans vert ni rouge (réservés à la hausse/baisse et aux décisions).
const SECTOR_COLORS = ["#4d7fe0", "#9b7fe8", "#3fb6c9", "#e08fc0", "#c9a23f", "#7f95b8", "#d98b5b", "#6fa8dc"];
export const sectorColor = (sector) => {
  let h = 0;
  for (const ch of mainSector(sector)) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return SECTOR_COLORS[h % SECTOR_COLORS.length];
};

// Mêmes seuils que `scoreColor` (src/data.js) : une seule légende à afficher.
export const CONFIDENCE_LEGEND = [
  { label: "≥ 75 %", color: "var(--positive)" },
  { label: "65–74 %", color: "var(--warning)" },
  { label: "< 65 %", color: "var(--negative)" },
];
