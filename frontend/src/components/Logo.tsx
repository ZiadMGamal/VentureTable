/** Pin + plate mark: "where to open" meets "restaurant". */
export function LogoMark({ size = 36 }: { size?: number }) {
  return (
    <svg className="logo-mark" width={size} height={size} viewBox="0 0 48 48" aria-hidden="true">
      <defs>
        <linearGradient id="vt-logo-g" x1="6" y1="4" x2="42" y2="44" gradientUnits="userSpaceOnUse">
          <stop stopColor="#2dd4bf" />
          <stop offset="1" stopColor="#0b6b60" />
        </linearGradient>
      </defs>
      <rect width="48" height="48" rx="14" fill="url(#vt-logo-g)" />
      <path d="M24 8.5c-6.9 0-12.5 5.3-12.5 12 0 8.6 12.5 19 12.5 19s12.5-10.4 12.5-19c0-6.7-5.6-12-12.5-12z" fill="#fff" />
      <circle cx="24" cy="20.5" r="7.2" fill="#0d7d71" />
      <circle cx="24" cy="20.5" r="4.6" fill="none" stroke="#fff" strokeWidth="1.4" opacity=".9" />
      <circle cx="24" cy="20.5" r="1.9" fill="#fbbf24" />
    </svg>
  );
}

export default function Logo({ onDark = false, size = 34 }: { onDark?: boolean; size?: number }) {
  return (
    <span className={`logo${onDark ? ' on-dark' : ''}`}>
      <LogoMark size={size} />
      <span className="logo-word">Venture<b>Table</b></span>
    </span>
  );
}
