const ALLOWED_EXACT_HOSTS = new Set([
    'stream.shortlovers.id',
    'cdn.shortlovers.id',
    'api.shortlovers.id',
]);

function isAllowedSubtitleUrl(rawUrl: string): boolean {
    try {
        const parsed = new URL(rawUrl);
        if (parsed.protocol !== 'https:') return false;
        const host = parsed.hostname.toLowerCase();
        if (ALLOWED_EXACT_HOSTS.has(host)) return true;
        if (host.endsWith('.r2.dev') || host.endsWith('.r2.cloudflarestorage.com')) return true;
        return false;
    } catch {
        return false;
    }
}

export async function GET(request: Request) {
    try {
        const { searchParams } = new URL(request.url);
        const targetUrl = searchParams.get('url');

        if (!targetUrl) {
            return new Response('Missing url parameter', { status: 400 });
        }

        if (!isAllowedSubtitleUrl(targetUrl)) {
            return new Response('Forbidden subtitle host', { status: 403 });
        }

        const res = await fetch(targetUrl, { redirect: 'error' });
        
        if (!res.ok) {
            return new Response(`Failed to fetch from CDN: ${res.status}`, { status: res.status });
        }

        let text = await res.text();

        // Convert SRT to VTT if needed
        if (!text.trim().startsWith('WEBVTT')) {
            // Replace SRT comma with dot in timestamps
            // e.g. 00:00:02,426 --> 00:00:03,320
            text = 'WEBVTT\n\n' + text.replace(/(\d{2}:\d{2}:\d{2}),(\d{3})/g, '$1.$2');
        }

        return new Response(text, {
            headers: {
                'Content-Type': 'text/vtt; charset=utf-8',
                'Access-Control-Allow-Origin': '*',
                'Cache-Control': 'public, max-age=3600'
            }
        });
    } catch (e: any) {
        console.error("VTT Proxy Error:", e);
        return new Response(e.message || "Failed to proxy VTT", { status: 500 });
    }
}
