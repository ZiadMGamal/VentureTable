import { useState } from 'react';
import type { CSSProperties, ReactNode } from 'react';
import { api } from '../api';
import { count, money } from '../format';
import type { Analysis, Venture } from '../types';
import { Icon } from './Icons';
import type { IconName } from './Icons';
import { CityMap } from './Illustrations';
import MapView, { gradeColor } from './MapView';
import { CountUp, Reveal } from './Reveal';

const RADII = [500, 1000, 2000];
const radiusLabel = (r: number) => (r >= 1000 ? `${r / 1000} km` : `${r} m`);
const GRADES = ['A', 'B', 'C', 'N'] as const;

function Kpi({ icon, label, children }: { icon: IconName; label: string; children: ReactNode }) {
  return (
    <div className="kpi">
      <span className="kpi-ic"><Icon name={icon} size={18} /></span>
      <span className="kpi-label">{label}</span>
      <b className="kpi-val">{children}</b>
    </div>
  );
}

function Gauge({ value }: { value: number }) {
  const pct = Math.max(0, Math.min(1, value <= 1 ? value : value / 100));
  return (
    <svg className="gauge" viewBox="0 0 64 64" aria-hidden="true">
      <circle cx={32} cy={32} r={26} pathLength={100} className="gauge-bg" />
      <circle cx={32} cy={32} r={26} pathLength={100} className="gauge-fg" strokeDasharray="100"
        style={{ strokeDashoffset: 100 - pct * 100 } as CSSProperties} />
    </svg>
  );
}

export default function AnalysisPanel({ venture }: { venture: Venture }) {
  const [radius, setRadius] = useState(1000);
  const [result, setResult] = useState<Analysis | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [showAll, setShowAll] = useState(false);

  async function run() {
    setBusy(true);
    setError('');
    try {
      setResult(
        await api.analyze(venture.id, { address: venture.address, lat: venture.lat, lon: venture.lon, radius_m: radius }),
      );
      setShowAll(false);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Analysis failed');
    } finally {
      setBusy(false);
    }
  }

  const sorted = result ? [...result.competitors].sort((a, b) => a.distance_m - b.distance_m) : [];
  const rows = showAll ? sorted : sorted.slice(0, 12);
  const dist: Record<string, number> = { A: 0, B: 0, C: 0, N: 0 };
  sorted.forEach((c) => { dist[c.grade ?? 'N'] = (dist[c.grade ?? 'N'] ?? 0) + 1; });
  const ft = result?.area.foot_traffic_score ?? null;

  return (
    <div>
      <div className="toolbar">
        <div className="seg" role="group" aria-label="Search radius">
          {RADII.map((r) => (
            <button key={r} type="button" className={radius === r ? 'on' : ''} aria-pressed={radius === r} onClick={() => setRadius(r)}>{radiusLabel(r)}</button>
          ))}
        </div>
        <button className="btn" onClick={run} disabled={busy}>
          <Icon name="target" size={18} /> {busy ? 'Analyzing...' : result ? 'Re-run analysis' : 'Analyze location'}
        </button>
      </div>
      {error && <p className="error" role="alert">{error}</p>}

      {!result && !busy && (
        <div className="empty with-art">
          <div className="empty-art"><CityMap /></div>
          <h3>See what is around your address</h3>
          <p>Run the analysis to get competitors, median income, population and foot traffic within your chosen radius.</p>
        </div>
      )}

      {busy && !result && (
        <div aria-busy="true">
          <div className="kpis">{[0, 1, 2, 3].map((i) => <div key={i} className="kpi skeleton-card"><div className="skeleton line" /><div className="skeleton" /></div>)}</div>
          <div className="map skeleton" />
        </div>
      )}

      {result && (
        <div className={busy ? 'dim' : ''}>
          <div className="kpis">
            <Kpi icon="utensils" label={`Competitors (${venture.cuisine})`}><CountUp value={result.area.competitor_count} /></Kpi>
            <Kpi icon="dollar" label="Median income">
              {result.area.median_income == null ? 'n/a' : <CountUp value={result.area.median_income} format={money} />}
            </Kpi>
            <Kpi icon="users" label="Population">
              {result.area.population == null ? 'n/a' : <CountUp value={result.area.population} format={count} />}
            </Kpi>
            <Kpi icon="chart" label="Foot traffic score">
              {ft == null ? 'n/a' : (
                <span className="ft"><Gauge value={ft} /><CountUp value={ft} decimals={ft % 1 ? 2 : 0} /></span>
              )}
            </Kpi>
          </div>
          {result.area.as_of && <p className="muted small">Data as of {result.area.as_of}. ZIP {result.area.zipcode}.</p>}

          <MapView analysis={result} />

          <Reveal>
            <div className="panel">
              <div className="panel-head">
                <h3>Competitors within {radiusLabel(result.radius_m)}</h3>
                <div className="legend">
                  {GRADES.map((g) => (
                    <span key={g}><i className="dot" style={{ background: gradeColor(g === 'N' ? null : g) }} />{g === 'N' ? 'Not graded' : `Grade ${g}`} ({dist[g]})</span>
                  ))}
                </div>
              </div>
              {sorted.length > 0 && (
                <div className="gdist" aria-hidden="true">
                  {GRADES.map((g) => dist[g] > 0 && <i key={g} className={`g${g}`} style={{ width: `${(dist[g] / sorted.length) * 100}%` }} />)}
                </div>
              )}
              <div className="table-wrap">
                <table className="table">
                  <thead>
                    <tr><th>Name</th><th>Cuisine</th><th>Grade</th><th>Score</th><th>Distance</th></tr>
                  </thead>
                  <tbody>
                    {rows.map((c) => (
                      <tr key={c.camis}>
                        <td><b>{c.dba}</b></td>
                        <td>{c.cuisine}</td>
                        <td><span className="dot" style={{ background: gradeColor(c.grade) }} /> {c.grade ?? 'n/a'}</td>
                        <td>{c.score ?? 'n/a'}</td>
                        <td>
                          <span className="dcell">{Math.round(c.distance_m)} m
                            <span className="dbar"><i style={{ width: `${Math.min(100, (c.distance_m / result.radius_m) * 100)}%` }} /></span>
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {sorted.length > 12 && (
                <button className="btn ghost sm more" onClick={() => setShowAll((s) => !s)}>{showAll ? 'Show fewer' : `Show all ${sorted.length}`}</button>
              )}
              <p className="muted small">Lower inspection score is better.</p>
            </div>
          </Reveal>
        </div>
      )}
    </div>
  );
}
