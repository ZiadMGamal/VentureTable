const BASE: string = import.meta.env.VITE_API_BASE_URL ?? '/api/v1';

let token: string | null = localStorage.getItem('vt_token');

export function setToken(t: string | null) {
  token = t;
  if (t) localStorage.setItem('vt_token', t);
  else localStorage.removeItem('vt_token');
}

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

function headers(json: boolean): Record<string, string> {
  const h: Record<string, string> = {};
  if (json) h['Content-Type'] = 'application/json';
  if (token) h['Authorization'] = `Bearer ${token}`;
  return h;
}

async function check(res: Response, path: string): Promise<Response> {
  if (res.ok) return res;
  // Session expired: go back to login (but not for a wrong password on /auth/*)
  if (res.status === 401 && !path.startsWith('/auth/')) {
    setToken(null);
    localStorage.removeItem('vt_user');
    window.location.href = '/login';
  }
  let message = res.statusText || `Request failed (${res.status})`;
  try {
    const body = await res.json();
    message = body.detail ?? body.message ?? body.title ?? message;
  } catch {
    /* body is not JSON */
  }
  throw new ApiError(res.status, message);
}

export async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const res = await check(
    await fetch(`${BASE}${path}`, {
      method,
      headers: headers(true),
      body: body === undefined ? undefined : JSON.stringify(body),
    }),
    path,
  );
  return (res.status === 204 ? undefined : await res.json()) as T;
}

export async function download(path: string): Promise<Blob> {
  const res = await check(await fetch(`${BASE}${path}`, { headers: headers(false) }), path);
  return res.blob();
}

/** POST and read a Server-Sent Events stream. Each `data:` frame is a JSON string chunk; `[DONE]` ends it. */
export async function* streamSSE(path: string, body: unknown): AsyncGenerator<string> {
  const res = await check(
    await fetch(`${BASE}${path}`, { method: 'POST', headers: headers(true), body: JSON.stringify(body) }),
    path,
  );
  if (!res.body) throw new ApiError(500, 'No response stream');
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buf = '';
  for (;;) {
    const { value, done } = await reader.read();
    if (done) return;
    // Some proxies / PHP servers use \r\n line endings; normalise so frames still split on a blank line.
    buf += decoder.decode(value, { stream: true }).replace(/\r\n/g, '\n');
    let idx: number;
    while ((idx = buf.indexOf('\n\n')) >= 0) {
      const frame = buf.slice(0, idx);
      buf = buf.slice(idx + 2);
      if (frame.startsWith('event: error')) throw new ApiError(502, 'The AI advisor is unavailable right now.');
      const line = frame.split('\n').find((l) => l.startsWith('data:'));
      if (!line) continue;
      const data = line.slice(5).trim();
      if (data === '[DONE]') return;
      try {
        yield JSON.parse(data) as string;
      } catch {
        yield data;
      }
    }
  }
}
