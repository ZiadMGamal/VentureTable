import { createContext, useContext, useState } from 'react';
import type { ReactNode } from 'react';
import { api } from '../api';
import { setToken } from '../api/client';
import type { AuthResult, Role, User } from '../types';

interface AuthCtx {
  user: User | null;
  login(email: string, password: string): Promise<void>;
  register(email: string, password: string, role: Role): Promise<void>;
  logout(): void;
}

const Ctx = createContext<AuthCtx | null>(null);

function loadUser(): User | null {
  try {
    return JSON.parse(localStorage.getItem('vt_user') ?? 'null') as User | null;
  } catch {
    return null;
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(loadUser);

  const save = (r: AuthResult) => {
    setToken(r.token);
    localStorage.setItem('vt_user', JSON.stringify(r.user));
    setUser(r.user);
  };

  const value: AuthCtx = {
    user,
    login: async (email, password) => save(await api.login(email, password)),
    register: async (email, password, role) => save(await api.register(email, password, role)),
    logout: () => {
      setToken(null);
      localStorage.removeItem('vt_user');
      setUser(null);
    },
  };

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAuth(): AuthCtx {
  const c = useContext(Ctx);
  if (!c) throw new Error('useAuth must be used inside AuthProvider');
  return c;
}
