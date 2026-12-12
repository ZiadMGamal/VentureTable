import type { Api } from '../types';
import { download, request, streamSSE } from './client';

export const realApi: Api = {
  register: (email, password, role) => request('POST', '/auth/register', { email, password, role }),
  login: (email, password) => request('POST', '/auth/login', { email, password }),
  listVentures: () => request('GET', '/ventures'),
  createVenture: (v) => request('POST', '/ventures', v),
  getVenture: (id) => request('GET', `/ventures/${id}`),
  analyze: (id, p) => request('POST', `/ventures/${id}/analysis`, p),
  chat: (id, question, history) => streamSSE(`/ventures/${id}/chat`, { question, history }),
  startPlan: (id) => request('POST', `/ventures/${id}/plan`),
  getJob: (jobId) => request('GET', `/jobs/${jobId}`),
  getPlan: (id) => request('GET', `/ventures/${id}/plan?format=json`),
  downloadPlan: (id, format) => download(`/ventures/${id}/plan?format=${format}`),
};
