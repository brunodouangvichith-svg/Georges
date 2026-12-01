// Logo George : le bruit du marché (tracé heurté) se lisse en une courbe
// lisible, qui s'arrête juste avant le point : la décision reste à l'utilisateur.
// Même dessin que public/favicon.svg et les icônes PWA.
export default function Logo({ size = 28, className = "", dotColor = "var(--accent)" }) {
  return (
    <span className={`inline-flex items-center gap-2.5 ${className}`}>
      <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true">
        <rect width="64" height="64" rx="14" fill="#0f1626" />
        <g transform="translate(-1 4)">
          <polyline
            points="11,34 14,25 17,43 20,29 23,40 26,33 29,37"
            fill="none"
            stroke="#4d7fe0"
            strokeOpacity=".55"
            strokeWidth="2.4"
            strokeLinejoin="round"
            strokeLinecap="round"
          />
          <path d="M29 37C37 37 40 29 45 23" fill="none" stroke="#dbe5fb" strokeWidth="3.6" strokeLinecap="round" />
          <circle cx="51" cy="16.5" r="4.6" fill="#4d7fe0" />
        </g>
      </svg>
      <span className="display font-bold tracking-tight">
        George<span style={{ color: dotColor }}>.</span>
      </span>
    </span>
  );
}
