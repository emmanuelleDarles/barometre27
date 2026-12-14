const CACHE = 'b27-pwa-themes-v6';

const CORE = [
    '/',
    '/index.html',
    '/data/resultats.js',
    '/data/resultats.json',
    '/pwa/app.js',
    '/pwa/app.css',
    '/manifest.webmanifest',
    '/pwa/icon-192.png',
    '/pwa/icon-512.png'
];

async function network(request, timeout = 4000) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeout);

    try {
        return await fetch(request, {
            cache: 'no-store',
            signal: controller.signal
        });
    } finally {
        clearTimeout(timer);
    }
}

self.addEventListener('install', event => {
    event.waitUntil((async () => {
        const cache = await caches.open(CACHE);

        await Promise.allSettled(
            CORE.map(async path => {
                const response = await network(path);
                if (response.ok) {
                    await cache.put(path, response);
                }
            })
        );

        await self.skipWaiting();
    })());
});

self.addEventListener('activate', event => {
    event.waitUntil((async () => {
        await self.clients.claim();
    })());
});

const stale = new Set();

async function notify(id) {
    if (!id) return;
    stale.add(id);

    try {
        const client = await self.clients.get(id);
        if (client) {
            client.postMessage({type: 'B27_STALE'});
        }
    } catch {}
}

self.addEventListener('message', event => {
    if (
        event.data?.type === 'B27_STATUS' &&
        stale.has(event.source?.id)
    ) {
        event.source.postMessage({type: 'B27_STALE'});
    }
});

self.addEventListener('fetch', event => {
    const request = event.request;
    const url = new URL(request.url);

    if (
        request.method !== 'GET' ||
        url.origin !== self.location.origin ||
        request.headers.has('range')
    ) return;

    const navigation = request.mode === 'navigate';
    const data = url.pathname.startsWith('/data/');

    const asset =
        /\.(css|js|png|ico|woff2?|svg|json|csv|webmanifest)$/
        .test(url.pathname);

    if (!navigation && !data && !asset) return;

    event.respondWith((async () => {
        const cache = await caches.open(CACHE);

        try {
            const response = await network(request);

            if (response.status >= 500) {
                throw new Error('Server unavailable');
            }

            if (response.ok) {
                try {
                    await cache.put(request, response.clone());
                } catch {}
            }

            return response;

        } catch {
            let cached = await cache.match(request);

            if (!cached) {
                const keys = await caches.keys();

                for (const key of keys.reverse()) {
                    if (!key.startsWith('b27-pwa-')) continue;

                    const oldCache = await caches.open(key);
                    cached = await oldCache.match(request);

                    if (cached) break;
                }
            }

            if (cached) {
                await notify(
                    event.resultingClientId || event.clientId
                );
                return cached;
            }

            return new Response(
                'Ressource temporairement indisponible.',
                {
                    status: 503,
                    headers: {
                        'Content-Type': 'text/plain; charset=utf-8'
                    }
                }
            );
        }
    })());
});
