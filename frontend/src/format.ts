import type { IconName } from './components/Icons';

const usd = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 });
const int = new Intl.NumberFormat('en-US');

export const money = (n: number | null | undefined) => (n == null ? 'n/a' : usd.format(n));
export const count = (n: number | null | undefined) => (n == null ? 'n/a' : int.format(n));
export const sleep = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));

export const SECTION_TITLES: Record<string, string> = {
  concept: 'Concept',
  market: 'Market',
  location: 'Location',
  menu_ideas: 'Menu ideas',
  startup_cost: 'Start-up cost',
  risks: 'Risks',
};

export const SECTION_ICONS: Record<string, IconName> = {
  concept: 'bulb',
  market: 'chart',
  location: 'pin',
  menu_ideas: 'utensils',
  startup_cost: 'dollar',
  risks: 'flag',
};

export interface CuisineTheme { emoji: string; from: string; to: string }

const DEFAULT_THEME: CuisineTheme = { emoji: '🍽️', from: '#0f766e', to: '#34d399' };
const THEMES: Record<string, CuisineTheme> = {
  italian: { emoji: '🍝', from: '#dc2626', to: '#f59e0b' },
  pizza: { emoji: '🍕', from: '#ea580c', to: '#facc15' },
  american: { emoji: '🍔', from: '#1d4ed8', to: '#38bdf8' },
  burger: { emoji: '🍔', from: '#b45309', to: '#f59e0b' },
  chinese: { emoji: '🥡', from: '#be123c', to: '#fb7185' },
  mexican: { emoji: '🌮', from: '#15803d', to: '#facc15' },
  japanese: { emoji: '🍣', from: '#9f1239', to: '#fb923c' },
  sushi: { emoji: '🍣', from: '#9f1239', to: '#fb923c' },
  ramen: { emoji: '🍜', from: '#c2410c', to: '#fbbf24' },
  cafe: { emoji: '☕', from: '#78350f', to: '#d97706' },
  indian: { emoji: '🍛', from: '#c2410c', to: '#fde047' },
  thai: { emoji: '🍜', from: '#0f766e', to: '#a3e635' },
  greek: { emoji: '🥙', from: '#0369a1', to: '#7dd3fc' },
  mediterranean: { emoji: '🥗', from: '#047857', to: '#6ee7b7' },
  korean: { emoji: '🍲', from: '#b91c1c', to: '#fb923c' },
  bakery: { emoji: '🥐', from: '#a16207', to: '#fcd34d' },
  seafood: { emoji: '🦞', from: '#be123c', to: '#38bdf8' },
  bbq: { emoji: '🍖', from: '#7c2d12', to: '#f97316' },
};

export function cuisineTheme(cuisine?: string | null): CuisineTheme {
  return THEMES[(cuisine ?? '').trim().toLowerCase()] ?? DEFAULT_THEME;
}

/** "Italian restaurant", but "Cafe" and "Pizza" read better without the word restaurant. */
export function venueTitle(cuisine: string): string {
  return /cafe|bakery|pizza|bar|diner|bbq/i.test(cuisine) ? cuisine : `${cuisine} restaurant`;
}

export function greeting(now = new Date()): string {
  const h = now.getHours();
  return h < 5 ? 'Working late' : h < 12 ? 'Good morning' : h < 18 ? 'Good afternoon' : 'Good evening';
}

export const initials = (email?: string | null) => (email ?? '?').charAt(0).toUpperCase();
