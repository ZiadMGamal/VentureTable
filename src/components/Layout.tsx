import { useEffect, useState } from 'react';
import { Link, NavLink, Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext';
import { initials } from '../format';
import { Icon } from './Icons';
import Logo from './Logo';

export function RequireAuth() {
  const { user } = useAuth();
  return user ? <Outlet /> : <Navigate to="/login" replace />;
}

/** Public marketing header; authenticated pages use the workspace sidebar below. */
export function SiteHeader({ overlay = false }: { overlay?: boolean }) {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const { pathname } = useLocation();
  useEffect(() => { setOpen(false); }, [pathname]);
  useEffect(() => {
    if (!overlay) return;
    const on = () => setScrolled(window.scrollY > 24);
    on(); window.addEventListener('scroll', on, { passive: true });
    return () => window.removeEventListener('scroll', on);
  }, [overlay]);
  return (
    <header className={`topbar ${overlay ? 'overlay' : 'solid'}${scrolled ? ' scrolled' : ''}`}>
      <div className="topbar-inner">
        <Link to="/" className="brand" aria-label="VentureTable home"><Logo onDark /></Link>
        <button className="menu-btn" aria-label="Menu" aria-expanded={open} onClick={() => setOpen((o) => !o)}><Icon name={open ? 'close' : 'menu'} /></button>
        <div className={`topbar-menu${open ? ' open' : ''}`}>
          {user ? <>
            <nav aria-label="Main">
              <NavLink to="/ventures" className={({isActive}) => isActive ? 'active' : undefined}><Icon name="list" size={17}/> My ventures</NavLink>
              <NavLink to="/ventures/new" className={({isActive}) => isActive ? 'active' : undefined}><Icon name="plus" size={17}/> New venture</NavLink>
            </nav>
            <div className="spacer" />
            <span className="user-chip"><i>{initials(user.email)}</i><span>{user.email}</span></span>
            <button className="btn ghost-light sm" onClick={logout}><Icon name="logout" size={16}/> Log out</button>
          </> : <>
            {overlay && <nav aria-label="Sections"><a href="#features">Features</a><a href="#trust">Trust</a><a href="#how">How it works</a></nav>}
            <div className="spacer" />
            <Link to="/login" className="btn ghost-light sm">Log in</Link>
            <Link to="/register" className="btn amber sm">Get started</Link>
          </>}
        </div>
      </div>
    </header>
  );
}

export function SiteFooter() {
  return <footer className="footer"><div className="wrap footer-inner"><Logo onDark size={30}/><p>Data: NYC Open Data and US Census. Map: © OpenStreetMap contributors.</p><span>© {new Date().getFullYear()} VentureTable</span></div></footer>;
}

export default function Layout() {
  const { user, logout } = useAuth();
  const { pathname } = useLocation();
  const demo = import.meta.env.VITE_USE_MOCK === 'true';
  return (
    <div className="workspace-shell">
      <aside className="workspace-sidebar">
        <NavLink to="/ventures" className="workspace-brand"><Logo onDark /></NavLink>
        <div className="sidebar-caption">WORKSPACE</div>
        <nav className="workspace-nav" aria-label="Workspace navigation">
          <NavLink to="/ventures" end className={({ isActive }) => `workspace-link${isActive ? ' active' : ''}`}>
            <Icon name="list" size={18} /><span>My ventures</span>
          </NavLink>
          <NavLink to="/ventures/new" className={({ isActive }) => `workspace-link${isActive ? ' active' : ''}`}>
            <Icon name="plus" size={18} /><span>New venture</span>
          </NavLink>
        </nav>
        <div className="sidebar-bottom">
          <div className="sidebar-help">
            <span className="help-icon"><Icon name="bulb" size={18} /></span>
            <strong>Make your next move count.</strong>
            <p>Use market insights to validate your restaurant idea.</p>
            <NavLink to="/ventures/new">Start planning <Icon name="arrow" size={14} /></NavLink>
          </div>
          <div className="sidebar-profile">
            <span className="profile-avatar">{initials(user?.email ?? 'VT')}</span>
            <span className="profile-copy"><strong>{user?.email?.split('@')[0] ?? 'Workspace user'}</strong><small>{user?.role ?? 'OWNER'}</small></span>
            <button className="logout-icon" onClick={logout} aria-label="Log out" title="Log out"><Icon name="logout" size={18} /></button>
          </div>
        </div>
      </aside>
      <div className="workspace-main">
        <header className="workspace-topbar">
          <div className="breadcrumb"><span>VentureTable</span><b>/</b><strong>{pathname.includes('/new') ? 'Create venture' : pathname.includes('/ventures/') && pathname !== '/ventures' ? 'Venture workspace' : 'Overview'}</strong></div>
          <div className="topbar-actions">
            {demo && <span className="demo-pill">DEMO MODE</span>}
            <span className="topbar-status"><i /> All systems ready</span>
            <span className="topbar-avatar">{initials(user?.email ?? 'VT')}</span>
          </div>
        </header>
        <main className="workspace-content">
          <div key={pathname} className="page"><Outlet /></div>
        </main>
        <footer className="workspace-footer"><span>© {new Date().getFullYear()} VentureTable</span><span>Plan thoughtfully. Grow confidently.</span></footer>
      </div>
    </div>
  );
}
