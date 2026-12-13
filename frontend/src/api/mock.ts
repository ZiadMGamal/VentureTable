import { sleep } from '../format';
import type { Analysis, Api, Competitor, PlanSection, User, Venture } from '../types';
import { ApiError } from './client';

/* ------------------------------------------------------------------ *
 * Demo backend. Everything below is generated locally so the UI can be
 * shown without the PHP API. It is deterministic: the same venture and
 * radius always give the same competitors.
 * ------------------------------------------------------------------ */

const demoUser: User = { id: 1, email: 'demo@venturetable.test', role: 'OWNER' };
const AS_OF = '2026-12-01';

interface Hood {
  name: string; borough: string; zip: string; lat: number; lon: number;
  income: number; population: number; traffic: number;
  rent: number; equipment: number; staff: number;
  keys: string[];
}

const HOODS: Hood[] = [
  { name: 'Union Square', borough: 'Manhattan', zip: '10003', lat: 40.7359, lon: -73.9911, income: 128000, population: 55000, traffic: 0.86, rent: 16500, equipment: 95000, staff: 42000, keys: ['manhattan', 'union square', 'new york'] },
  { name: 'Williamsburg', borough: 'Brooklyn', zip: '11211', lat: 40.7142, lon: -73.9613, income: 96000, population: 77000, traffic: 0.78, rent: 11000, equipment: 85000, staff: 36000, keys: ['brooklyn', 'williamsburg', 'bedford'] },
  { name: 'Astoria', borough: 'Queens', zip: '11102', lat: 40.7701, lon: -73.9318, income: 82000, population: 29000, traffic: 0.64, rent: 8500, equipment: 80000, staff: 32000, keys: ['queens', 'astoria', 'steinway'] },
  { name: 'Mott Haven', borough: 'Bronx', zip: '10454', lat: 40.8095, lon: -73.9229, income: 38000, population: 23000, traffic: 0.52, rent: 6500, equipment: 75000, staff: 30000, keys: ['bronx', 'mott haven'] },
  { name: 'St. George', borough: 'Staten Island', zip: '10301', lat: 40.6437, lon: -74.0766, income: 71000, population: 30000, traffic: 0.45, rent: 6000, equipment: 72000, staff: 29000, keys: ['staten', 'st. george'] },
];

function hash(s: string): number {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
}
function rng(seed: number) {
  let s = seed || 1;
  return () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

function hoodFor(address: string | null | undefined): Hood {
  const a = (address ?? '').toLowerCase();
  return HOODS.find((h) => h.keys.some((k) => a.includes(k))) ?? HOODS[0];
}
function geocode(address: string): { lat: number; lon: number } {
  const h = hoodFor(address);
  const r = rng(hash(address));
  return { lat: h.lat + (r() - 0.5) * 0.006, lon: h.lon + (r() - 0.5) * 0.008 };
}

/* ---------------------------- ventures ---------------------------- */

const SEED: Venture[] = [
  { id: 1, cuisine: 'Italian', budget: 250000, seats: 40, address: 'Union Square, New York, NY', target_customers: 'Young professionals', preferred_boroughs: ['Manhattan'], client_name: null, lat: 40.7359, lon: -73.9911 },
  { id: 2, cuisine: 'Japanese', budget: 380000, seats: 28, address: 'Bedford Ave, Williamsburg, Brooklyn', target_customers: 'Creative professionals', preferred_boroughs: ['Brooklyn'], client_name: null, lat: 40.7172, lon: -73.9571 },
  { id: 3, cuisine: 'Cafe', budget: 120000, seats: 18, address: 'Steinway St, Astoria, Queens', target_customers: 'Students and remote workers', preferred_boroughs: ['Queens'], client_name: null, lat: 40.7568, lon: -73.9208 },
];

const STORE_KEY = 'vt_mock_ventures';
function loadVentures(): Venture[] {
  try {
    const raw = localStorage.getItem(STORE_KEY);
    return raw ? (JSON.parse(raw) as Venture[]) : [...SEED];
  } catch {
    return [...SEED];
  }
}
let ventures: Venture[] = loadVentures();
const persist = () => {
  try { localStorage.setItem(STORE_KEY, JSON.stringify(ventures)); } catch { /* storage unavailable */ }
};
const find = (id: number): Venture => {
  const v = ventures.find((x) => x.id === id);
  if (!v) throw new ApiError(404, 'Venture not found');
  return v;
};

/* ---------------------------- analysis ---------------------------- */

const BANK: Record<string, string[]> = {
  italian: ['Trattoria Roma', 'Pasta Piazza', 'Bella Napoli', 'Osteria Verde', 'Casa Rossa', 'Il Forno', 'Nonna Lucia', 'Vino e Farina', 'Luna Rossa', 'La Tavola', 'Via Veneto', 'Cucina Sorella'],
  japanese: ['Sakura Izakaya', 'Umi Sushi', 'Tokyo Ramen House', 'Kuma Robata', 'Hinode Kitchen', 'Matsu Sushi Bar', 'Ume Noodle', 'Koji Yakitori', 'Tsuki', 'Shiro Omakase', 'Nori Corner', 'Yuzu Table'],
  cafe: ['Daily Grind', 'Third Wave Coffee', 'Oak & Bean', 'The Rolling Pin', 'Morning Ritual', 'Copper Kettle', 'Little Brew', 'Common Grounds', 'Press & Pour', 'Sunday Roast', 'Bean Counter', 'Quiet Corner Cafe'],
  mexican: ['Casa Azul', 'El Camino Taqueria', 'Tacos Dona Rosa', 'La Cantina', 'Mezcal & Maiz', 'Cielito Lindo', 'Salsa Verde', 'Don Chuy', 'Agave Kitchen', 'Calle Doce', 'Taqueria Sol', 'La Esquina'],
  thai: ['Basil & Lime', 'Bangkok Street', 'Lotus Thai', 'Siam Garden', 'Pad Thai House', 'Chiang Mai Kitchen', 'Khao Soi Club', 'Thai Orchid', 'Mango Sticky', 'Lemongrass Corner', 'Soi 7', 'Golden Elephant'],
  indian: ['Saffron Route', 'Masala Lane', 'Delhi Darbar', 'Tandoor House', 'Curry Leaf', 'Bombay Bites', 'Spice Market', 'Mumbai Social', 'Jaipur Kitchen', 'Chai Wala', 'Naan Stop', 'Tikka Table'],
  chinese: ['Golden Dragon', 'Lucky Noodle', 'Jade Garden', 'Szechuan Pavilion', 'Dumpling Alley', 'Peking Palace', 'Wok & Roll', 'Canton House', 'Red Lantern', 'Pearl River', 'Mama Wong', 'Hunan Kitchen'],
  pizza: ['Slice Society', 'Coal Fire Pizza', 'Joes Corner Slice', 'Brooklyn Crust', 'Pie Guys', 'Margherita Bros', 'Dough Co.', 'Fire & Crust', 'Metro Slice', 'Pizza Pronto', 'Neon Slice', 'Stoned Oven'],
  american: ['The Local Grill', 'Eagle Diner', 'Main Street Tavern', 'Smokestack', 'Hudson Burger Co.', 'Liberty Kitchen', 'Rustic Fork', 'The Daily Plate', 'Brass Rail', 'Union Tap & Grill', 'Corner Booth', 'Hometown Eats'],
};
const PREFIX = ['Golden', 'Little', 'Urban', 'Corner', 'Blue', 'Maple', 'Hudson', 'Orchard', 'Saffron', 'Juniper', 'Copper', 'Harbor', 'Velvet', 'Iron', 'Olive', 'Sunset'];
const SUFFIX = ['Kitchen', 'House', 'Table', 'Bistro', 'Eatery', 'Social', 'Room', 'Garden'];

/** At least 40 distinct names: the cuisine's own bank first, then unique "Prefix Cuisine Suffix" combinations. */
function namesFor(cuisine: string, r: () => number): string[] {
  const label = cuisine.trim() || 'Local';
  const combos = PREFIX.flatMap((p) => SUFFIX.map((s) => `${p} ${label} ${s}`));
  for (let i = combos.length - 1; i > 0; i--) {
    const j = Math.floor(r() * (i + 1));
    [combos[i], combos[j]] = [combos[j], combos[i]];
  }
  return [...(BANK[cuisine.trim().toLowerCase()] ?? []), ...combos];
}

function analysisFor(v: Venture, p: { lat?: number | null; lon?: number | null; radius_m: number }): Analysis {
  const hood = hoodFor(v.address);
  const lat = p.lat ?? v.lat ?? hood.lat;
  const lon = p.lon ?? v.lon ?? hood.lon;
  const r = rng(hash(`${v.id}:${v.cuisine}:${lat.toFixed(4)}:${lon.toFixed(4)}`));
  const names = namesFor(v.cuisine, r);
  const pool: Competitor[] = Array.from({ length: 40 }, (_, i) => {
    const dist = 2000 * Math.pow(r(), 1.2);
    const ang = r() * Math.PI * 2;
    const pick = r();
    const grade = pick < 0.62 ? 'A' : pick < 0.82 ? 'B' : pick < 0.88 ? 'C' : null;
    const score = grade === 'A' ? Math.floor(r() * 14) : grade === 'B' ? 14 + Math.floor(r() * 14) : grade === 'C' ? 28 + Math.floor(r() * 20) : null;
    return {
      camis: String(40000000 + (hash(`${v.id}-${i}`) % 9999999)),
      dba: names[i],
      cuisine: v.cuisine, grade, score,
      distance_m: dist,
      lat: lat + (dist / 111320) * Math.cos(ang),
      lon: lon + (dist / (111320 * Math.cos((lat * Math.PI) / 180))) * Math.sin(ang),
    };
  });
  const competitors = pool.filter((c) => c.distance_m <= p.radius_m);
  return {
    center: { lat, lon }, radius_m: p.radius_m,
    area: { zipcode: hood.zip, median_income: hood.income, population: hood.population, competitor_count: competitors.length, foot_traffic_score: hood.traffic, as_of: AS_OF },
    competitors,
  };
}

const lastAnalysis = new Map<number, Analysis>();
const analysisOf = (v: Venture): Analysis => lastAnalysis.get(v.id) ?? analysisFor(v, { radius_m: 1000 });

/* ------------------------------ text ------------------------------ */

const $ = (n: number) => `$${n.toLocaleString('en-US')}`;
const pct = (a: number, b: number) => (b ? Math.round((a / b) * 100) : 0);
const km = (m: number) => (m >= 1000 ? `${m / 1000} km` : `${m} m`);

function facts(v: Venture) {
  const h = hoodFor(v.address);
  const a = analysisOf(v);
  const sorted = [...a.competitors].sort((x, y) => x.distance_m - y.distance_m);
  const gradeA = a.competitors.filter((c) => c.grade === 'A').length;
  return { h, a, n: a.competitors.length, nearest: sorted[0] ? Math.round(sorted[0].distance_m) : null, gradeA, shareA: pct(gradeA, a.competitors.length) };
}

function advisorAnswer(v: Venture, q: string): string {
  const { h, a, n, nearest, shareA } = facts(v);
  const text = q.toLowerCase();
  const where = `${h.name} (${h.zip})`;
  if (text.includes('risk')) {
    return `The main risks for a ${v.cuisine} restaurant in ${where}:\n\n1. Rent. Commercial rent in ${h.borough} is estimated at ${$(h.rent)} per month in our data, which is the biggest fixed cost.\n2. Competition. There are ${n} ${v.cuisine} competitors within ${km(a.radius_m)}${nearest ? `, the closest only ${nearest} m away` : ''}.\n3. Budget. Your budget of ${$(v.budget)} has to cover equipment (about ${$(h.equipment)}) and staff (about ${$(h.staff)}) before the first sale.\n\nA lease with a clear exit clause reduces the first risk the most.`;
  }
  if (text.includes('compet')) {
    return `Within ${a.radius_m} m of your address there are ${n} ${v.cuisine} restaurants${nearest ? `, and the nearest is ${nearest} m away` : ''}. ${shareA}% of them hold an A inspection grade, so the quality bar is ${shareA >= 60 ? 'high' : 'moderate'}.\n\nTo stand out, compete on a clear niche or a better price-to-quality ratio rather than on a generic menu.`;
  }
  return `${where} looks ${h.traffic >= 0.7 ? 'promising' : 'workable'} for a ${v.cuisine} restaurant. The median household income is ${$(h.income)} and the foot traffic score is ${h.traffic}.\n\nThe main watch-out is competition: ${n} similar restaurants within ${km(a.radius_m)}. Run the location analysis with a smaller radius to see who is closest, then ask me about risks or costs.`;
}

function planSections(v: Venture): PlanSection[] {
  const { h, a, n, nearest, shareA } = facts(v);
  const cuisine = v.cuisine;
  const src = [
    { source: 'NYC Open Data, DOHMH Restaurant Inspection Results', as_of: AS_OF },
    { source: 'US Census Bureau, ACS 5-year estimates', as_of: AS_OF },
  ];
  const text: Record<string, string> = {
    concept: `A ${cuisine} restaurant with ${v.seats} seats in ${h.name}, ${h.borough}, aimed at ${(v.target_customers || 'neighborhood diners').toLowerCase()}.\n\nThe concept starts with a focused menu that the kitchen can execute well at a ${v.seats}-seat scale. The planned budget is ${$(v.budget)}.`,
    market: `${h.name} (ZIP ${h.zip}) has a population of ${h.population.toLocaleString('en-US')} and a median household income of ${$(h.income)}.\n\nThere are ${n} ${cuisine} competitors within ${km(a.radius_m)}, and ${shareA}% of them hold an A inspection grade. The market is active, so differentiation matters more than price.`,
    location: `The chosen address in ${h.name} has a foot traffic score of ${h.traffic}${nearest ? `, and the nearest ${cuisine} competitor is ${nearest} m away` : ''}.\n\nA street-level site with a visible storefront will benefit most from the existing foot traffic.`,
    menu_ideas: `Build a short menu around signature ${cuisine} dishes, a seasonal special that changes weekly, and one dependable lunch offer for office workers nearby.\n\nKeep the ingredient list small so food cost stays predictable at ${v.seats} seats.`,
    startup_cost: `Estimated cost bands for ${h.borough}:\n\nRent: ${$(h.rent)} per month\nEquipment: ${$(h.equipment)}\nStaff: ${$(h.staff)}\n\nYour budget is ${$(v.budget)}. Compare it with these bands before signing a lease.`,
    risks: `Rent of ${$(h.rent)} per month is the largest fixed cost.\n\nWith ${n} ${cuisine} competitors within ${km(a.radius_m)}, customer acquisition will need a clear reason to choose you. Review these risks with a local advisor before committing.`,
  };
  return Object.keys(text).map((key) => ({ key, text: text[key], valid: true, unsupported_numbers: [], citations: src }));
}

/* ------------------------------ API ------------------------------ */

const jobs = new Map<string, number>();
const donePlans = new Set<number>();
let nextId = Math.max(0, ...ventures.map((v) => v.id)) + 1;

export const mockApi: Api = {
  async register(email, _password, role) {
    await sleep(500);
    return { token: 'mock-token', user: { id: 1, email, role } };
  },
  async login(email) {
    await sleep(500);
    return { token: 'mock-token', user: { ...demoUser, email } };
  },
  async listVentures() {
    await sleep(450);
    return [...ventures];
  },
  async createVenture(input) {
    await sleep(600);
    const { lat, lon } = geocode(input.address);
    const created: Venture = { ...input, id: nextId++, lat, lon };
    ventures = [...ventures, created];
    persist();
    return created;
  },
  async getVenture(id) {
    await sleep(250);
    return find(id);
  },
  async analyze(id, p) {
    await sleep(1100);
    const result = analysisFor(find(id), p);
    lastAnalysis.set(id, result);
    return result;
  },
  async *chat(id, question) {
    await sleep(500);
    const reply = advisorAnswer(find(id), question);
    for (const word of reply.split(/(\s+)/)) {
      await sleep(22);
      yield word;
    }
  },
  async startPlan(id) {
    find(id);
    await sleep(350);
    const jobId = `job-${Date.now()}`;
    jobs.set(jobId, 0);
    donePlans.add(id);
    return { job_id: jobId };
  },
  async getJob(jobId) {
    await sleep(250);
    const polls = (jobs.get(jobId) ?? 0) + 1;
    jobs.set(jobId, polls);
    return { job_id: jobId, status: polls < 2 ? 'queued' : polls < 4 ? 'running' : 'done' };
  },
  async getPlan(id) {
    await sleep(350);
    if (!donePlans.has(id)) throw new ApiError(404, 'No plan yet');
    return { status: 'done', sections: planSections(find(id)) };
  },
  async downloadPlan(id, format) {
    await sleep(350);
    const sections = planSections(find(id));
    const body = format === 'json'
      ? JSON.stringify({ sections }, null, 2)
      : sections.map((s) => `${s.key.toUpperCase()}\n${s.text}`).join('\n\n');
    return new Blob([body], { type: format === 'json' ? 'application/json' : 'text/plain' });
  },
};
