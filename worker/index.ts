// Static-asset worker for milovate.com with a strict security-header envelope.

const SECURITY_HEADERS: Record<string, string> = {
  'Content-Security-Policy': [
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self' https://fonts.googleapis.com",
    'font-src https://fonts.gstatic.com',
    "img-src 'self' data: blob:",
    "connect-src 'self'",
    "worker-src 'self' blob:",
    "object-src 'none'",
    "base-uri 'self'",
    "frame-ancestors 'none'",
    "form-action 'none'",
    'upgrade-insecure-requests',
  ].join('; '),
  'Strict-Transport-Security': 'max-age=63072000; includeSubDomains; preload',
  'X-Content-Type-Options': 'nosniff',
  'X-Frame-Options': 'DENY',
  'Referrer-Policy': 'strict-origin-when-cross-origin',
  'Permissions-Policy': 'camera=(), microphone=(), geolocation=(), payment=(), usb=(), browsing-topics=()',
  'Cross-Origin-Opener-Policy': 'same-origin',
  'Cross-Origin-Resource-Policy': 'same-origin',
};

const ROBOTS = `User-agent: *
Allow: /
Disallow: /assets/

Sitemap: https://milovate.com/sitemap.txt
`;

const SITEMAP = ['/', '/blog/', '/blog/pre-spice-mass/']
  .map((path) => `https://milovate.com${path}`)
  .join('\n');

export default {
  async fetch(request, env): Promise<Response> {
    const url = new URL(request.url);
    if (request.method !== 'GET' && request.method !== 'HEAD') {
      return withHeaders(new Response('Method Not Allowed', { status: 405, headers: { Allow: 'GET, HEAD' } }));
    }
    // The post's first address.
    if (/^\/blog\/homepage-picture(\/|$)/.test(url.pathname)) return withHeaders(new Response(null, { status: 301, headers: { Location: '/blog/pre-spice-mass/' } }));
    if (url.pathname === '/robots.txt') return withHeaders(text(ROBOTS));
    if (url.pathname === '/sitemap.txt') return withHeaders(text(SITEMAP));

    // Never serve dotfiles or source maps even if they slip into the asset bundle.
    if (/\/\.|\.map$/.test(url.pathname)) return withHeaders(new Response('Not Found', { status: 404 }));

    return withHeaders(await env.ASSETS.fetch(request));
  },
} satisfies ExportedHandler<{ ASSETS: Fetcher }>;

function text(body: string): Response {
  return new Response(body, { headers: { 'Content-Type': 'text/plain; charset=utf-8', 'Cache-Control': 'public, max-age=3600' } });
}

function withHeaders(response: Response): Response {
  const out = new Response(response.body, response);
  for (const [name, value] of Object.entries(SECURITY_HEADERS)) out.headers.set(name, value);
  out.headers.delete('Server');
  out.headers.delete('X-Powered-By');
  return out;
}
