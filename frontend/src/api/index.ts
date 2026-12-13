import type { Api } from '../types';
import { mockApi } from './mock';
import { realApi } from './real';

export const api: Api = import.meta.env.VITE_USE_MOCK === 'true' ? mockApi : realApi;
