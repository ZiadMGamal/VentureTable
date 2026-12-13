export type Role = 'OWNER' | 'CONSULTANT' | 'ADMIN';

export interface User {
  id: number;
  email: string;
  role: Role;
}

export interface Venture {
  id: number;
  cuisine: string;
  budget: number;
  seats: number;
  target_customers?: string | null;
  preferred_boroughs?: string[] | null;
  address?: string | null;
  lat?: number | null;
  lon?: number | null;
  client_name?: string | null;
}

export interface VentureInput {
  cuisine: string;
  budget: number;
  seats: number;
  target_customers: string;
  preferred_boroughs: string[];
  address: string;
  client_name?: string;
}

export interface Competitor {
  camis: string;
  dba: string;
  cuisine: string;
  grade: string | null;
  score: number | null;
  lat: number;
  lon: number;
  distance_m: number;
}

export interface AreaStats {
  zipcode: string;
  median_income: number | null;
  population: number | null;
  competitor_count: number;
  foot_traffic_score: number | null;
  as_of: string | null;
}

export interface Analysis {
  center: { lat: number; lon: number };
  radius_m: number;
  area: AreaStats;
  competitors: Competitor[];
}

export type JobStatus = 'queued' | 'running' | 'done' | 'failed';

export interface Job {
  job_id: string;
  status: JobStatus;
}

export interface Citation {
  source: string;
  as_of: string | null;
}

export interface PlanSection {
  key: string;
  text: string;
  valid: boolean;
  unsupported_numbers: string[];
  citations: Citation[];
}

export interface Plan {
  status: JobStatus;
  sections: PlanSection[];
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
}

export interface AuthResult {
  token: string;
  user: User;
}

export interface AnalysisParams {
  address?: string | null;
  lat?: number | null;
  lon?: number | null;
  radius_m: number;
}

export type PlanFormat = 'pdf' | 'docx' | 'json';

/** Everything the UI needs from the backend. Real and mock versions implement this. */
export interface Api {
  register(email: string, password: string, role: Role): Promise<AuthResult>;
  login(email: string, password: string): Promise<AuthResult>;
  listVentures(): Promise<Venture[]>;
  createVenture(v: VentureInput): Promise<Venture>;
  getVenture(id: number): Promise<Venture>;
  analyze(id: number, p: AnalysisParams): Promise<Analysis>;
  chat(id: number, question: string, history: ChatMessage[]): AsyncGenerator<string>;
  startPlan(id: number): Promise<{ job_id: string }>;
  getJob(jobId: string): Promise<Job>;
  getPlan(id: number): Promise<Plan>;
  downloadPlan(id: number, format: PlanFormat): Promise<Blob>;
}
