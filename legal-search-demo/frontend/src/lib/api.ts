// Typed fetch helpers to the FastAPI backend. Same-origin /api in prod; the vite
// dev server proxies /api to uvicorn (see vite.config.ts).

export interface Result {
  id: string;
  score: number;
  court: string;
  charge: string;
  snippet_html: string;
}

export interface Doc {
  id: string;
  court: string;
  level: string;
  date: string;
  charge: string;
  summary: string;
  full_text: string;
}

export type Mode = 'dense' | 'keyword' | 'hybrid';

async function post<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  });
  if (!res.ok) {
    throw new Error(`Yêu cầu thất bại (${res.status}) tại ${path}`);
  }
  return res.json() as Promise<T>;
}

export const spell = (text: string) =>
  post<{ corrected: string }>('/api/spell', { text });

export const search = (query: string, mode: Mode = 'hybrid', rerank = false) =>
  post<{ results: Result[] }>('/api/search', { query, mode, rerank });

export async function getDoc(id: string): Promise<Doc> {
  const res = await fetch(`/api/doc/${encodeURIComponent(id)}`);
  if (!res.ok) throw new Error(`Không tải được bản án (${res.status})`);
  return res.json() as Promise<Doc>;
}
