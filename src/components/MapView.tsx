import L from 'leaflet';
import { useEffect, useRef } from 'react';
import type { Analysis } from '../types';

const esc = (s: string) =>
  s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

export const gradeColor = (g: string | null) =>
  g === 'A' ? '#16a34a' : g === 'B' ? '#d97706' : g === 'C' ? '#dc2626' : '#64748b';

/** Real interactive map: OpenStreetMap tiles + Leaflet. Competitor pins pop in one after another. */
export default function MapView({ analysis }: { analysis: Analysis }) {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const { lat, lon } = analysis.center;
    // Wheel zoom is off until you click the map, so scrolling the page never gets hijacked.
    const map = L.map(el, { scrollWheelZoom: false }).setView([lat, lon], 15);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '&copy; OpenStreetMap contributors',
    }).addTo(map);

    const circle = L.circle([lat, lon], {
      radius: analysis.radius_m, color: '#0d9488', weight: 2, dashArray: '6 6', fillColor: '#14b8a6', fillOpacity: 0.08,
    }).addTo(map);

    L.marker([lat, lon], {
      zIndexOffset: 1000,
      icon: L.divIcon({
        className: 'mk', iconSize: [28, 28], iconAnchor: [14, 14],
        html: '<span class="mk-pulse"></span><span class="mk-core"></span>',
      }),
    }).addTo(map).bindPopup('<b>Your location</b>');

    analysis.competitors.forEach((c, i) => {
      const grade = c.grade ?? 'N';
      L.marker([c.lat, c.lon], {
        icon: L.divIcon({
          className: 'mk', iconSize: [16, 16], iconAnchor: [8, 8],
          html: `<span class="mk-dot g${esc(grade)}" style="animation-delay:${Math.min(i * 45, 900)}ms"></span>`,
        }),
      }).addTo(map).bindPopup(
        `<b>${esc(c.dba)}</b><br/>${esc(c.cuisine)} · Grade ${esc(c.grade ?? 'n/a')}<br/>${Math.round(c.distance_m)} m away`,
      );
    });
    map.fitBounds(circle.getBounds(), { padding: [24, 24] });

    map.on('click', () => map.scrollWheelZoom.enable());
    map.on('mouseout', () => map.scrollWheelZoom.disable());

    // The map sits in a tab that can be hidden: fix its size when it becomes visible again.
    const ro = new ResizeObserver(() => map.invalidateSize());
    ro.observe(el);
    return () => {
      ro.disconnect();
      map.remove();
    };
  }, [analysis]);

  return <div ref={ref} className="map" />;
}
