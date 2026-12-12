import { useEffect, useState } from 'react';
import type { CSSProperties } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api';
import { useAuth } from '../auth/AuthContext';
import { Icon } from '../components/Icons';
import Logo from '../components/Logo';
import { Reveal } from '../components/Reveal';
import { cuisineTheme, greeting, money, venueTitle } from '../format';
import { spotlight } from '../hooks';
import type { Venture } from '../types';

function VentureCard({ v }: { v: Venture }) {
  const t = cuisineTheme(v.cuisine);
  return (
    <Link to={`/ventures/${v.id}`} className="vcard" onMouseMove={spotlight}
      style={{ '--from': t.from, '--to': t.to } as CSSProperties}>
      <div className="vcard-art">
        <span className="vcard-emoji">{t.emoji}</span>
        {v.client_name && <span className="vcard-badge">Client: {v.client_name}</span>}
      </div>
      <div className="vcard-body">
        <h3>{venueTitle(v.cuisine)}</h3>
        <div className="meta">
          <span>{money(v.budget)}</span>
          <span>{v.seats} seats</span>
        </div>
        {v.address && <p className="addr"><Icon name="pin" size={15} /> {v.address}</p>}
        <span className="vcard-go">Open <Icon name="arrow" size={16} /></span>
      </div>
    </Link>
  );
}

export default function VenturesPage() {
  const { user } = useAuth();
  const [ventures, setVentures] = useState<Venture[] | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    api.listVentures().then(setVentures).catch((e) => setError(e instanceof Error ? e.message : 'Could not load ventures'));
  }, []);

  const name = user?.email.split('@')[0] ?? '';
  return (
    <div>
      <section className="banner">
        <div>
          <p className="banner-hi">{greeting()}, {name}</p>
          <h1>My ventures</h1>
          <p className="banner-sub">Each venture is a restaurant idea with its own location analysis, advisor chat and business plan.</p>
        </div>
        <Link className="btn amber lg" to="/ventures/new"><Icon name="plus" size={18} /> New venture</Link>
      </section>

      {error && <p className="error" role="alert">{error}</p>}

      {!ventures && !error && (
        <div className="grid" aria-busy="true">
          {[0, 1, 2].map((i) => <div key={i} className="vcard skeleton-card"><div className="skeleton" /><div className="skeleton line" /><div className="skeleton line short" /></div>)}
        </div>
      )}

      {ventures && ventures.length === 0 && (
        <div className="empty">
          <Logo size={56} />
          <h3>No ventures yet</h3>
          <p>Create your first restaurant idea to analyze a location and generate a business plan.</p>
          <Link className="btn" to="/ventures/new">Create a venture</Link>
        </div>
      )}

      <div className="grid">
        {ventures?.map((v, i) => <Reveal key={v.id} delay={i * 70}><VentureCard v={v} /></Reveal>)}
      </div>
    </div>
  );
}
