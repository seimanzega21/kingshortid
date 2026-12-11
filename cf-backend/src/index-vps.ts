/**
 * VPS Hono App — tanpa Cloudflare Bindings
 * Gantikan `c.env.X` dengan `process.env.X` via serverEnv adapter.
 */
import { Hono } from 'hono';
import { cors } from 'hono/cors';
import { logger } from 'hono/logger';
import { secureHeaders } from 'hono/secure-headers';
import { apiLimiter } from './middleware/rate-limit';

import auth from './routes/auth';
import dramasRoute from './routes/dramas';
import episodesRoute from './routes/episodes';
import userRoute from './routes/user';
import rewardsRoute from './routes/rewards';
import coinsRoute from './routes/coins';
import notificationsRoute from './routes/notifications';
import categoriesRoute from './routes/categories';
import settingsRoute from './routes/settings';
import adminRoute from './routes/admin';
import webhooksRoute from './routes/webhooks';
import { serverEnv } from './env';
import { privacyPolicyHtml, deleteAccountHtml } from './pages';
import {
    renderLandingPageHtml,
    renderDramaSharePageHtml,
    resolveLandingTheme,
    FREE_WEB_EPISODE_LIMIT,
    type LandingDrama,
    type LandingTheme,
    type WebEpisodeItem,
} from './landing';
import { getDb, parseJsonArray } from './db';
import { dramas, episodes } from './db/schema';
import { eq, desc, asc, and, lte, sql } from 'drizzle-orm';

// Inject env as fake Cloudflare Bindings so all routes work unchanged
type VpsEnv = {
    Bindings: {
        SUPABASE_URL: string;
        SUPABASE_DB_PASSWORD: string;
        JWT_SECRET: string;
        ADMIN_API_KEY: string;
        FIREBASE_SERVICE_ACCOUNT: string;
        REVENUECAT_WEBHOOK_SECRET: string;
        REVENUECAT_SECRET_KEY: string;
    };
    Variables: Record<string, unknown>;
};

const app = new Hono<VpsEnv>();

// Inject process.env into c.env for all routes
app.use('*', async (c, next) => {
    c.env.SUPABASE_URL = serverEnv.SUPABASE_URL;
    c.env.SUPABASE_DB_PASSWORD = serverEnv.SUPABASE_DB_PASSWORD;
    c.env.JWT_SECRET = serverEnv.JWT_SECRET;
    c.env.ADMIN_API_KEY = serverEnv.ADMIN_API_KEY;
    c.env.FIREBASE_SERVICE_ACCOUNT = serverEnv.FIREBASE_SERVICE_ACCOUNT;
    c.env.REVENUECAT_WEBHOOK_SECRET = serverEnv.REVENUECAT_WEBHOOK_SECRET;
    c.env.REVENUECAT_SECRET_KEY = serverEnv.REVENUECAT_SECRET_KEY;
    await next();
});

// Global middleware
app.use('*', cors({
    origin: (origin) => {
        const allowed = [
            'https://shortlovers.id',
            'https://www.shortlovers.id',
            'https://admin.shortlovers.id',
            'https://kingshort.id',
        ];
        // Allow mobile app (no origin) and known web origins
        if (!origin || allowed.includes(origin)) return origin || '';
        return '';
    },
    allowHeaders: ['Content-Type', 'Authorization'],
    allowMethods: ['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'OPTIONS'],
}));
app.use('*', secureHeaders());
app.use('*', logger());
app.use('/api/*', apiLimiter);

// app-ads.txt for AdMob verification (served on shortlovers.id via Traefik)
app.get('/app-ads.txt', (c) => {
    return c.text('google.com, pub-6488135194537188, DIRECT, f08c47fec0942fa0\n', 200, {
        'Content-Type': 'text/plain',
        'Cache-Control': 'public, max-age=86400',
    });
});

// Privacy Policy page (Google Play requirement)
app.get('/privacy', (c) => {
    return c.html(privacyPolicyHtml);
});

// Account Deletion page (Google Play requirement)
app.get('/delete-account', (c) => {
    return c.html(deleteAccountHtml);
});

// Android App Links verification (Digital Asset Links)
app.get('/.well-known/assetlinks.json', (c) => {
    return c.json([
        {
            relation: ['delegate_permission/common.handle_all_urls'],
            target: {
                namespace: 'android_app',
                package_name: 'id.kingshort.mobile',
                sha256_cert_fingerprints: [
                    // Upload key (sideloaded / debug builds)
                    '0D:DC:20:6C:99:2F:78:C5:7E:1A:1B:3C:CB:1E:22:62:D5:34:17:EF:96:BD:84:69:9C:E6:EB:E2:6B:E0:AD:98',
                    // Google Play app signing key (production Play Store installs)
                    'EB:42:05:68:00:EE:8C:81:74:3B:C4:71:CC:78:21:1B:92:EB:0C:BC:53:8B:DA:9D:94:FC:D5:9D:AE:28:F1:7E',
                ],
            },
        },
    ], 200, {
        'Content-Type': 'application/json',
        'Cache-Control': 'public, max-age=86400',
    });
});

// Official Landing Page (HTML on shortlovers.id) / JSON Health Check (api.shortlovers.id & non-HTML)
app.get('/', async (c) => {
    const accept = c.req.header('accept') || '';
    const host = (c.req.header('host') || '').toLowerCase();

    if (accept.includes('text/html') && !host.startsWith('api.')) {
        let landingDramas: LandingDrama[] = [];
        let landingTheme: LandingTheme = 'gold';
        try {
            const db = getDb(c.env.SUPABASE_URL, c.env.SUPABASE_DB_PASSWORD);
            const [topDramas, themeRows] = await Promise.all([
                db
                    .select({
                        id: dramas.id,
                        title: dramas.title,
                        description: dramas.description,
                        cover: dramas.cover,
                        totalEpisodes: dramas.totalEpisodes,
                        views: dramas.views,
                        rating: dramas.rating,
                        genres: dramas.genres,
                    })
                    .from(dramas)
                    .where(eq(dramas.isActive, true))
                    .orderBy(desc(dramas.createdAt))
                    .limit(300),
                db.execute(sql`SELECT value FROM app_settings WHERE key = 'landingTheme' LIMIT 1`),
            ]);

            const rawTheme = (themeRows as any[])?.[0]?.value;
            landingTheme = resolveLandingTheme(rawTheme);

            landingDramas = topDramas.map((d) => ({
                id: d.id,
                title: d.title,
                description: '',
                cover: d.cover && d.cover.startsWith('/api/uploads')
                    ? `https://admin.shortlovers.id${d.cover}`
                    : (d.cover || ''),
                totalEpisodes: d.totalEpisodes || 0,
                views: d.views || 0,
                rating: Number(d.rating || 0),
                genres: parseJsonArray(d.genres),
            }));
        } catch (err) {
            console.error('Landing dramas fetch error:', err);
        }

        c.header('Cache-Control', 'public, s-maxage=60, stale-while-revalidate=30');
        return c.html(renderLandingPageHtml(landingDramas, landingTheme));
    }

    return c.json({
        status: 'ok',
        service: 'KingShortID API',
        version: '2.0.1',
        runtime: 'Bun (VPS)',
    });
});

// Dynamic Drama Watch & Share Page (https://shortlovers.id/drama/:id)
// Strictly serves ONLY episodes 1..10 video URLs; Ep 11+ are gated behind Play Store download.
app.get('/drama/:id', async (c) => {
    const id = c.req.param('id');
    try {
        const db = getDb(c.env.SUPABASE_URL, c.env.SUPABASE_DB_PASSWORD);
        const rows = await db
            .select({
                id: dramas.id,
                title: dramas.title,
                description: dramas.description,
                cover: dramas.cover,
                totalEpisodes: dramas.totalEpisodes,
                views: dramas.views,
                rating: dramas.rating,
                genres: dramas.genres,
            })
            .from(dramas)
            .where(and(eq(dramas.id, id), eq(dramas.isActive, true)))
            .limit(1);

        const d = rows[0];
        if (!d) return c.redirect('/');

        const [epRows, themeRows] = await Promise.all([
            db
                .select({
                    episodeNumber: episodes.episodeNumber,
                    title: episodes.title,
                    videoUrl: episodes.videoUrl,
                })
                .from(episodes)
                .where(
                    and(
                        eq(episodes.dramaId, d.id),
                        eq(episodes.isActive, true),
                        lte(episodes.episodeNumber, FREE_WEB_EPISODE_LIMIT)
                    )
                )
                .orderBy(asc(episodes.episodeNumber)),
            db.execute(sql`SELECT value FROM app_settings WHERE key = 'landingTheme' LIMIT 1`),
        ]);

        const landingTheme = resolveLandingTheme((themeRows as any[])?.[0]?.value);

        const freeEpisodes: WebEpisodeItem[] = epRows
            .filter((e) => Boolean(e.videoUrl))
            .map((e) => ({
                episodeNumber: e.episodeNumber,
                title: e.title || `Episode ${e.episodeNumber}`,
                videoUrl: e.videoUrl as string,
            }));

        c.header('Cache-Control', 'public, s-maxage=60, stale-while-revalidate=30');
        return c.html(
            renderDramaSharePageHtml(
                {
                    id: d.id,
                    title: d.title,
                    description: d.description || '',
                    cover: d.cover || '',
                    totalEpisodes: d.totalEpisodes || 0,
                    views: d.views || 0,
                    rating: Number(d.rating || 0),
                    genres: Array.isArray(d.genres) ? (d.genres as string[]) : [],
                },
                freeEpisodes,
                landingTheme
            )
        );
    } catch (err) {
        console.error('Drama share page error:', err);
        return c.redirect('/');
    }
});

app.get('/health', (c) => c.json({
    status: 'ok',
    timestamp: new Date().toISOString(),
    db: process.env.SUPABASE_URL ? 'configured' : 'missing',
}));

app.get('/api/health', (c) => c.json({
    status: 'ok',
    timestamp: new Date().toISOString(),
    db: process.env.SUPABASE_URL ? 'configured' : 'missing',
}));

// Cache-Control for read-heavy GET endpoints (CDN edge caching)
app.use('/api/dramas/*', async (c, next) => {
    await next();
    if (c.req.method === 'GET' && c.res.status === 200) {
        c.res.headers.set('Cache-Control', 'public, s-maxage=300, stale-while-revalidate=60');
    }
});
app.use('/api/categories/*', async (c, next) => {
    await next();
    if (c.req.method === 'GET' && c.res.status === 200) {
        c.res.headers.set('Cache-Control', 'public, s-maxage=600, stale-while-revalidate=120');
    }
});
app.use('/api/settings', async (c, next) => {
    await next();
    if (c.req.method === 'GET' && c.res.status === 200) {
        c.res.headers.set('Cache-Control', 'public, s-maxage=3600, stale-while-revalidate=300');
    }
});

// Mount routes (sama persis dengan index.ts)
app.route('/api/auth', auth);
app.route('/api/dramas', dramasRoute);
app.route('/api/episodes', episodesRoute);
app.route('/api/user', userRoute);
app.route('/api/rewards', rewardsRoute);
app.route('/api/coins', coinsRoute);
app.route('/api/notifications', notificationsRoute);
app.route('/api/categories', categoriesRoute);
app.route('/api/settings', settingsRoute);
app.route('/api/admin', adminRoute);
app.route('/api/webhooks', webhooksRoute);

// 404 handler
app.notFound((c) => c.json({ error: 'Not found', path: c.req.path }, 404));

// Error handler
app.onError((err, c) => {
    console.error('Unhandled error:', err);
    return c.json({ error: 'Internal server error' }, 500);
});

export default app;
