// Pure client-side SPA: the FastAPI backend serves a single fallback page and the
// app routes on the client. No SSR/prerender (adapter-static fallback handles it).
export const ssr = false;
export const prerender = false;
