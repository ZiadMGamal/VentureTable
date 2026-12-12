import type { ReactNode } from 'react';

/* Deterministic pseudo-random so the skyline looks the same on every render. */
function rng(seed: number) {
  let s = seed;
  return () => {
    s = (s * 1664525 + 1013904223) % 4294967296;
    return s / 4294967296;
  };
}

function layer(seed: number, minH: number, maxH: number, cls: string, windows: boolean): ReactNode[] {
  const r = rng(seed);
  const out: ReactNode[] = [];
  let x = -10;
  let n = 0;
  while (x < 1450) {
    const w = 36 + Math.floor(r() * 54);
    const h = minH + Math.floor(r() * (maxH - minH));
    const y = 300 - h;
    out.push(<rect key={`b${seed}-${n}`} className={cls} x={x} y={y} width={w} height={h} rx={2} />);
    if (r() > 0.78) out.push(<rect key={`t${seed}-${n}`} className={cls} x={x + w * 0.3} y={y - 14} width={w * 0.4} height={14} rx={1} />);
    if (windows) {
      const cols = Math.floor((w - 12) / 12);
      const rows = Math.floor((h - 18) / 16);
      for (let c = 0; c < cols; c++) {
        for (let k = 0; k < rows; k++) {
          if (r() > 0.8) {
            out.push(
              <rect key={`w${seed}-${n}-${c}-${k}`} className="sk-win" x={x + 8 + c * 12} y={y + 10 + k * 16}
                width={5} height={7} rx={1} style={{ animationDelay: `${Math.floor(r() * 6000)}ms` }} />,
            );
          }
        }
      }
    }
    x += w + 2 + Math.floor(r() * 6);
    n++;
  }
  return out;
}

const BACK = layer(3, 60, 170, 'sk-back', false);
const FRONT = layer(11, 40, 150, 'sk-front', true);

/** City skyline silhouette with a lit landmark tower. Colours come from CSS (.sk-back / .sk-front / .sk-win). */
export function Skyline({ className = '' }: { className?: string }) {
  return (
    <svg className={`skyline ${className}`.trim()} viewBox="0 0 1440 300" preserveAspectRatio="xMidYMax slice" aria-hidden="true">
      <g>{BACK}</g>
      <g>{FRONT}</g>
      <g className="sk-front">
        <rect x={1000} y={118} width={62} height={182} />
        <rect x={1010} y={88} width={42} height={32} />
        <rect x={1020} y={62} width={22} height={28} />
        <rect x={1028} y={30} width={5} height={34} />
      </g>
      <circle className="sk-beacon" cx={1030.5} cy={28} r={3.2} />
    </svg>
  );
}

const PINS = [
  { x: 238, y: 150, g: 'A' }, { x: 352, y: 168, g: 'A' }, { x: 280, y: 262, g: 'B' }, { x: 372, y: 248, g: 'A' },
  { x: 214, y: 222, g: 'C' }, { x: 318, y: 118, g: 'A' }, { x: 404, y: 206, g: 'B' }, { x: 190, y: 170, g: 'A' },
  { x: 262, y: 318, g: 'N' }, { x: 440, y: 140, g: 'A' }, { x: 150, y: 268, g: 'B' }, { x: 336, y: 300, g: 'A' },
  { x: 470, y: 290, g: 'A' }, { x: 110, y: 120, g: 'N' },
];
const GRADE_FILL: Record<string, string> = { A: '#22c55e', B: '#f59e0b', C: '#ef4444', N: '#94a3b8' };

/** Stylised dark city map with a radius ring and competitor pins popping in. Pure SVG, no tiles. */
export function CityMap() {
  const vs = Array.from({ length: 17 }, (_, i) => -200 + i * 62);
  const hs = Array.from({ length: 23 }, (_, i) => -200 + i * 38);
  return (
    <svg className="citymap" viewBox="0 0 560 400" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
      <defs>
        <clipPath id="cm-clip"><rect width="560" height="400" /></clipPath>
        <radialGradient id="cm-glow" cx="50%" cy="50%" r="50%">
          <stop offset="0" stopColor="#14b8a6" stopOpacity=".35" />
          <stop offset="1" stopColor="#14b8a6" stopOpacity="0" />
        </radialGradient>
      </defs>
      <rect width="560" height="400" className="cm-bg" />
      <g clipPath="url(#cm-clip)">
        <path d="M0 0H52C84 110 36 250 66 400H0z" className="cm-water" />
        <g transform="rotate(-29 280 200)">
          {vs.map((x, i) => <line key={`v${x}`} x1={x} y1={-200} x2={x} y2={620} className={i % 4 === 0 ? 'cm-ave' : 'cm-st'} />)}
          {hs.map((y, i) => <line key={`h${y}`} x1={-200} y1={y} x2={760} y2={y} className={i % 5 === 0 ? 'cm-ave' : 'cm-st'} />)}
          <rect x={338} y={92} width={84} height={50} rx={8} className="cm-park" />
        </g>
        <path d="M120 400L470 0" className="cm-diag" />
        <circle cx={300} cy={210} r={175} fill="url(#cm-glow)" />
        <circle cx={300} cy={210} r={120} className="cm-ring" />
        {PINS.map((p, i) => (
          <circle key={i} className="cm-pin" cx={p.x} cy={p.y} r={6.5} fill={GRADE_FILL[p.g]}
            style={{ animationDelay: `${700 + i * 110}ms` }} />
        ))}
        <circle cx={300} cy={210} r={11} className="cm-ping" />
        <circle cx={300} cy={210} r={9} className="cm-center" />
        <circle cx={300} cy={210} r={3.2} fill="#fbbf24" />
      </g>
    </svg>
  );
}
