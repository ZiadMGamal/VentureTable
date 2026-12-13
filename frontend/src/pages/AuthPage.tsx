import { useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext';
import { Icon } from '../components/Icons';
import { Skyline } from '../components/Illustrations';
import Logo from '../components/Logo';
import type { Role } from '../types';

const DEMO = import.meta.env.VITE_USE_MOCK === 'true';

export default function AuthPage({ mode }: { mode: 'login' | 'register' }) {
  const { user, login, register } = useAuth();
  const nav = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState<Role>('OWNER');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (user) nav('/ventures', { replace: true });
  }, [user, nav]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      if (mode === 'login') await login(email, password);
      else await register(email, password, role);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong');
    } finally {
      setBusy(false);
    }
  }

  const isLogin = mode === 'login';
  return (
    <div className="auth auth-split">
      <aside className="auth-side">
        <Link to="/" className="brand"><Logo onDark /></Link>
        <div className="auth-pitch">
          <h2>Open the right restaurant, in the right place.</h2>
          <ul>
            <li><Icon name="check" size={18} /> Competition, income and foot traffic on a map</li>
            <li><Icon name="check" size={18} /> A six-section business plan in minutes</li>
            <li><Icon name="check" size={18} /> An AI advisor that answers from your data</li>
          </ul>
        </div>
        <Skyline className="auth-sky" />
      </aside>

      <section className="auth-main">
        <form className="auth-card" onSubmit={submit}>
          <h1>{isLogin ? 'Welcome back' : 'Create your account'}</h1>
          <p className="muted">{isLogin ? 'Log in to continue to your ventures.' : 'Analyze locations and generate business plans.'}</p>
          {DEMO && <p className="hint">Demo mode: use any email and a password with 8 or more characters.</p>}
          <label>Email
            <input type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} />
          </label>
          <label>Password
            <input type="password" required minLength={8} autoComplete={isLogin ? 'current-password' : 'new-password'}
              value={password} onChange={(e) => setPassword(e.target.value)} />
          </label>
          {!isLogin && (
            <label>I am a
              <select value={role} onChange={(e) => setRole(e.target.value as Role)}>
                <option value="OWNER">Restaurant owner</option>
                <option value="CONSULTANT">Consultant</option>
              </select>
            </label>
          )}
          {error && <p className="error" role="alert">{error}</p>}
          <button className="btn lg" disabled={busy}>{busy ? 'Please wait...' : isLogin ? 'Log in' : 'Create account'}</button>
          <p className="muted small center">
            {isLogin ? <>No account? <Link to="/register">Register</Link></> : <>Already registered? <Link to="/login">Log in</Link></>}
          </p>
        </form>
      </section>
    </div>
  );
}
