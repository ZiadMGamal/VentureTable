import { useState } from 'react';
import type { CSSProperties } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api } from '../api';
import { useAuth } from '../auth/AuthContext';
import { Icon } from '../components/Icons';
import { cuisineTheme, money, venueTitle } from '../format';

const BOROUGHS = ['Manhattan', 'Brooklyn', 'Queens', 'Bronx', 'Staten Island'];
const CUISINES = ['Italian', 'American', 'Chinese', 'Pizza', 'Mexican', 'Japanese', 'Cafe', 'Indian', 'Thai'];
const BUDGETS = [100000, 250000, 500000, 1000000];
const TARGETS = ['Young professionals', 'Families', 'Students', 'Tourists', 'Office workers'];
const STEPS = ['Concept', 'Budget & size', 'Location'];

export default function VentureNewPage() {
  const { user } = useAuth();
  const nav = useNavigate();
  const [step, setStep] = useState(0);
  const [cuisine, setCuisine] = useState('');
  const [clientName, setClientName] = useState('');
  const [budget, setBudget] = useState('');
  const [seats, setSeats] = useState('');
  const [address, setAddress] = useState('');
  const [target, setTarget] = useState('');
  const [boroughs, setBoroughs] = useState<string[]>(['Manhattan']);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const valid = [cuisine.trim() !== '', Number(budget) > 0 && Number(seats) > 0, address.trim() !== ''];
  const theme = cuisineTheme(cuisine);

  function toggle(b: string) {
    setBoroughs((cur) => (cur.includes(b) ? cur.filter((x) => x !== b) : [...cur, b]));
  }
  const bumpSeats = (d: number) => setSeats(String(Math.max(1, (Number(seats) || 0) + d)));

  async function submit() {
    setBusy(true);
    setError('');
    try {
      const v = await api.createVenture({
        cuisine: cuisine.trim(),
        budget: Number(budget),
        seats: Number(seats),
        target_customers: target.trim(),
        preferred_boroughs: boroughs,
        address: address.trim(),
        client_name: user?.role === 'CONSULTANT' && clientName.trim() ? clientName.trim() : undefined,
      });
      nav(`/ventures/${v.id}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not create the venture');
      setBusy(false);
    }
  }

  return (
    <div className="wizard">
      <section className="wizard-main">
        <Link to="/ventures" className="back-link"><Icon name="arrow" size={15} className="flip" /> My ventures</Link>
        <h1>New venture</h1>
        <ol className="wsteps" aria-label="Progress">
          {STEPS.map((s, i) => (
            <li key={s} className={i === step ? 'on' : i < step ? 'done' : ''}>
              <span>{i < step ? <Icon name="check" size={14} /> : i + 1}</span>{s}
            </li>
          ))}
        </ol>

        <div key={step} className="wpane">
          {step === 0 && (
            <>
              <h2>What kind of restaurant?</h2>
              <div className="tiles" role="group" aria-label="Cuisine">
                {CUISINES.map((c) => (
                  <button key={c} type="button" className={`tile${cuisine.trim().toLowerCase() === c.toLowerCase() ? ' sel' : ''}`}
                    aria-pressed={cuisine.trim().toLowerCase() === c.toLowerCase()} onClick={() => setCuisine(c)}>
                    <b>{cuisineTheme(c).emoji}</b>{c}
                  </button>
                ))}
              </div>
              <label>Or type another cuisine
                <input value={cuisine} onChange={(e) => setCuisine(e.target.value)} placeholder="e.g. Korean" />
              </label>
              {user?.role === 'CONSULTANT' && (
                <label>Client name (optional)<input value={clientName} onChange={(e) => setClientName(e.target.value)} /></label>
              )}
            </>
          )}

          {step === 1 && (
            <>
              <h2>Budget and size</h2>
              <label>Budget (USD)
                <input type="number" min={1} value={budget} onChange={(e) => setBudget(e.target.value)} placeholder="250000" />
              </label>
              <div className="chips" role="group" aria-label="Quick budgets">
                {BUDGETS.map((b) => (
                  <button key={b} type="button" className={`chip-btn${Number(budget) === b ? ' sel' : ''}`} onClick={() => setBudget(String(b))}>{money(b)}</button>
                ))}
              </div>
              <label>Number of seats
                <div className="stepper-input">
                  <button type="button" aria-label="Fewer seats" onClick={() => bumpSeats(-5)}>-</button>
                  <input type="number" min={1} value={seats} onChange={(e) => setSeats(e.target.value)} placeholder="40" />
                  <button type="button" aria-label="More seats" onClick={() => bumpSeats(5)}>+</button>
                </div>
              </label>
            </>
          )}

          {step === 2 && (
            <>
              <h2>Where and for whom?</h2>
              <label>Address of the location
                <input value={address} onChange={(e) => setAddress(e.target.value)} placeholder="e.g. Union Square, New York" />
              </label>
              <label>Target customers
                <input value={target} onChange={(e) => setTarget(e.target.value)} placeholder="e.g. Young professionals" />
              </label>
              <div className="chips" role="group" aria-label="Suggested target customers">
                {TARGETS.map((t) => (
                  <button key={t} type="button" className={`chip-btn${target === t ? ' sel' : ''}`} onClick={() => setTarget(t)}>{t}</button>
                ))}
              </div>
              <fieldset>
                <legend>Preferred boroughs</legend>
                <div className="chips">
                  {BOROUGHS.map((b) => (
                    <button key={b} type="button" aria-pressed={boroughs.includes(b)} className={`chip-btn${boroughs.includes(b) ? ' sel' : ''}`} onClick={() => toggle(b)}>{b}</button>
                  ))}
                </div>
              </fieldset>
            </>
          )}
        </div>

        {error && <p className="error" role="alert">{error}</p>}
        <div className="row between wnav">
          <button className="btn ghost" onClick={() => setStep(step - 1)} disabled={step === 0 || busy}>Back</button>
          {step < 2 ? (
            <button className="btn" onClick={() => setStep(step + 1)} disabled={!valid[step]}>Next <Icon name="arrow" size={17} /></button>
          ) : (
            <button className="btn amber" onClick={submit} disabled={!valid[2] || busy}>{busy ? 'Saving...' : 'Create venture'}</button>
          )}
        </div>
      </section>

      <aside className="wizard-side" style={{ '--from': theme.from, '--to': theme.to } as CSSProperties}>
        <div className="preview-art"><span key={theme.emoji}>{theme.emoji}</span></div>
        <h3>{cuisine.trim() ? venueTitle(cuisine.trim()) : 'Your restaurant'}</h3>
        <ul className="sum">
          <li><Icon name="dollar" size={16} /> {Number(budget) > 0 ? money(Number(budget)) : 'Budget not set'}</li>
          <li><Icon name="users" size={16} /> {Number(seats) > 0 ? `${seats} seats` : 'Seats not set'}</li>
          <li><Icon name="pin" size={16} /> {address.trim() || 'Address not set'}</li>
          {target.trim() && <li><Icon name="target" size={16} /> {target.trim()}</li>}
        </ul>
        <p className="side-note">Next you will see the competition around this address, then generate the business plan.</p>
      </aside>
    </div>
  );
}
