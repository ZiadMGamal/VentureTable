import { useEffect, useState } from 'react';
import type { CSSProperties } from 'react';
import { Link, useParams } from 'react-router-dom';
import { api } from '../api';
import AnalysisPanel from '../components/AnalysisPanel';
import ChatPanel from '../components/ChatPanel';
import { Icon } from '../components/Icons';
import type { IconName } from '../components/Icons';
import PlanPanel from '../components/PlanPanel';
import { cuisineTheme, money, venueTitle } from '../format';
import type { Venture } from '../types';

type Tab = 'analysis' | 'advisor' | 'plan';
const TABS: { id: Tab; label: string; icon: IconName }[] = [
  { id: 'analysis', label: 'Location analysis', icon: 'pin' },
  { id: 'advisor', label: 'AI advisor', icon: 'chat' },
  { id: 'plan', label: 'Business plan', icon: 'doc' },
];

export default function VentureDetailPage() {
  const { id } = useParams();
  const ventureId = Number(id);
  const [venture, setVenture] = useState<Venture | null>(null);
  const [error, setError] = useState('');
  const [tab, setTab] = useState<Tab>('analysis');

  useEffect(() => {
    let alive = true; // ignore a slow response after navigating to another venture
    setVenture(null);
    setError('');
    api.getVenture(ventureId)
      .then((v) => alive && setVenture(v))
      .catch((e) => alive && setError(e instanceof Error ? e.message : 'Could not load the venture'));
    return () => {
      alive = false;
    };
  }, [ventureId]);

  if (error) return <p className="error">{error} <Link to="/ventures">Back to my ventures</Link></p>;
  if (!venture) return <div aria-busy="true"><div className="vhero skeleton-hero" /><div className="skeleton line" /></div>;

  const t = cuisineTheme(venture.cuisine);
  return (
    <div>
      <section className="vhero" style={{ '--from': t.from, '--to': t.to } as CSSProperties}>
        <Link to="/ventures" className="back-link light"><Icon name="arrow" size={15} className="flip" /> My ventures</Link>
        <div className="vhero-main">
          <div className="vhero-emoji">{t.emoji}</div>
          <div>
            <h1>{venueTitle(venture.cuisine)}</h1>
            <div className="meta on-dark">
              <span>{money(venture.budget)} budget</span>
              <span>{venture.seats} seats</span>
              {venture.address && <span><Icon name="pin" size={14} /> {venture.address}</span>}
              {venture.client_name && <span>Client: {venture.client_name}</span>}
            </div>
          </div>
        </div>
      </section>

      <div className="tabs" role="tablist">
        {TABS.map((x) => (
          <button key={x.id} role="tab" aria-selected={tab === x.id} className={tab === x.id ? 'tab active' : 'tab'} onClick={() => setTab(x.id)}>
            <Icon name={x.icon} size={17} /> {x.label}
          </button>
        ))}
      </div>
      {/* All panels stay mounted so the chat and the map keep their state when you switch tabs */}
      <div hidden={tab !== 'analysis'}><AnalysisPanel venture={venture} /></div>
      <div hidden={tab !== 'advisor'}><ChatPanel ventureId={venture.id} /></div>
      <div hidden={tab !== 'plan'}><PlanPanel ventureId={venture.id} /></div>
    </div>
  );
}
