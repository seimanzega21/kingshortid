import { Hono } from 'hono';
import { eq, and, sql, gte, desc } from 'drizzle-orm';
import { getDb } from '../db';
import { users, coinTransactions, dailyRewards } from '../db/schema';
import { Env, requireAuth } from '../middleware/auth';

const coinsRoute = new Hono<Env>();
coinsRoute.use('*', requireAuth);

const AD_REWARD = 20;
const MAX_ADS_PER_DAY = 10; // Tonton Iklan (Keuntungan Umum) = max 10/hari

const AD_FREE_PACKAGES = [
    { hours: 1,  coins: 1000,  label: 'Bebas Iklan 1 Jam' },
    { hours: 4,  coins: 3000,  label: 'Bebas Iklan 4 Jam' },
    { hours: 24, coins: 10000, label: 'Bebas Iklan 24 Jam' },
];

const TOPUP_PACKAGES = [
    { coins: 2000,  price: 5000,  label: '2.000 Koin' },
    { coins: 5000,  price: 10000, label: '5.000 Koin' },
    { coins: 12000, price: 20000, label: '12.000 Koin' },
];

function toWIBDateString(date: Date): string {
    const d = typeof date === 'string' || typeof date === 'number' ? new Date(date) : date;
    if (isNaN(d.getTime())) return '';
    return new Intl.DateTimeFormat('en-CA', {
        timeZone: 'Asia/Jakarta',
        year: 'numeric',
        month: '2-digit',
        day: '2-digit'
    }).format(d);
}

function isSameDay(date1: Date, date2: Date): boolean {
    return toWIBDateString(date1) === toWIBDateString(date2);
}

// ── GET /api/coins/status ────────────────────────────────────────────────────
coinsRoute.get('/status', async (c) => {
    try {
        const userId = c.get('user').id;
        const now = new Date();
        // WIB = UTC+7. Midnight WIB is 17:00 UTC of previous day.
        const wibNow = new Date(now.getTime() + 7 * 60 * 60 * 1000);
        const y = wibNow.getUTCFullYear();
        const m = wibNow.getUTCMonth();
        const d = wibNow.getUTCDate();
        const todayStart = new Date(Date.UTC(y, m, d) - 7 * 60 * 60 * 1000);
        const db = getDb(c.env.SUPABASE_URL, c.env.SUPABASE_DB_PASSWORD);

        const user = await db.select().from(users).where(eq(users.id, userId)).limit(1).then((r: any[]) => r[0]);
        if (!user) return c.json({ error: 'User not found' }, 404);

        // Count today's ads by type
        const todayGeneralAds = await db.select({ count: sql<number>`count(*)` })
            .from(dailyRewards)
            .where(and(
                eq(dailyRewards.userId, userId),
                eq(dailyRewards.rewardType, 'ad_general'),
                gte(dailyRewards.claimedAt, todayStart),
            ));
        const todayCekLainnya = await db.select({ count: sql<number>`count(*)` })
            .from(dailyRewards)
            .where(and(
                eq(dailyRewards.userId, userId),
                eq(dailyRewards.rewardType, 'cek_lainnya'),
                gte(dailyRewards.claimedAt, todayStart),
            ));

        const generalCount = Number(todayGeneralAds[0]?.count || 0);
        const cekLainnyaCount = Number(todayCekLainnya[0]?.count || 0);

        // Ad-free time remaining
        let adFreeRemaining = 0;
        if (user.adFreeExpiry && new Date(user.adFreeExpiry) > now) {
            adFreeRemaining = Math.max(0, Math.floor((new Date(user.adFreeExpiry).getTime() - now.getTime()) / 1000));
        }

        // VIP time remaining (for reference)
        let vipRemaining = 0;
        if (user.vipExpiry && new Date(user.vipExpiry) > now) {
            vipRemaining = Math.max(0, Math.floor((new Date(user.vipExpiry).getTime() - now.getTime()) / 1000));
        }

        const totalCoins = (user.coins || 0) + (user.purchasedCoins || 0);

        return c.json({
            coins: user.coins,
            purchasedCoins: user.purchasedCoins || 0,
            totalCoins,
            adWatchCount: 0,
            adsRemaining: 0,
            cekLainnyaCount,
            cekLainnyaRemaining: Math.max(0, 15 - cekLainnyaCount),
            totalAdCount: cekLainnyaCount,
            totalAdsRemaining: Math.max(0, 15 - cekLainnyaCount),
            adFreeRemaining,
            vipRemaining,
            adFreePackages: AD_FREE_PACKAGES,
            topupPackages: TOPUP_PACKAGES,
        });
    } catch (error) {
        console.error('Coins status error:', error);
        return c.json({ error: 'Failed to get coins status' }, 500);
    }
});

// ── POST /api/coins/watch-video (Bypasses adblockers, legacy alias /watch-ad supported) ──
// Idempotent when the client sends `adViewId` (one unique id per rewarded ad view):
// retries with the same id never credit twice. All claims for a user are serialized
// with a transaction-scoped advisory lock so the daily cap cannot be exceeded by parallel requests.
const AD_VIEW_ID_PATTERN = /^[A-Za-z0-9-]{8,64}$/;
const AD_VIEW_DEDUPE_WINDOW_MS = 3 * 24 * 60 * 60 * 1000;

export const watchVideoHandler = async (c: any) => {
    try {
        const userId = c.get('user').id;
        const body = await c.req.json().catch(() => ({}));
        const type = body?.type ?? 'general';
        const rawAdViewId = typeof body?.adViewId === 'string' ? body.adViewId.trim() : '';
        const adViewId = AD_VIEW_ID_PATTERN.test(rawAdViewId) ? rawAdViewId : null;

        const isCekLainnya = type === 'cek_lainnya';
        if (!isCekLainnya) {
            return c.json({ error: 'Iklan umum sudah diganti dengan Cek Lainnya (Ad). Silakan gunakan tombol Cek Lainnya.' }, 400);
        }
        const rewardType = 'cek_lainnya';
        const maxPerDay = 15;
        const rewardCoins = AD_REWARD; // 20

        const now = new Date();
        // WIB = UTC+7. Midnight WIB is 17:00 UTC of previous day.
        const wibNow = new Date(now.getTime() + 7 * 60 * 60 * 1000);
        const todayStart = new Date(Date.UTC(wibNow.getUTCFullYear(), wibNow.getUTCMonth(), wibNow.getUTCDate()) - 7 * 60 * 60 * 1000);
        const db = getDb(c.env.SUPABASE_URL, c.env.SUPABASE_DB_PASSWORD);

        const result = await db.transaction(async (tx) => {
            await tx.execute(sql`select pg_advisory_xact_lock(hashtext(${`ad_reward:${userId}`}))`);

            const countToday = async () => {
                const rows = await tx.select({ count: sql<number>`count(*)` })
                    .from(dailyRewards)
                    .where(and(
                        eq(dailyRewards.userId, userId),
                        eq(dailyRewards.rewardType, rewardType),
                        gte(dailyRewards.claimedAt, todayStart),
                    ));
                return Number(rows[0]?.count || 0);
            };

            if (adViewId) {
                const existing = await tx.select({ id: coinTransactions.id })
                    .from(coinTransactions)
                    .where(and(
                        eq(coinTransactions.userId, userId),
                        gte(coinTransactions.createdAt, new Date(now.getTime() - AD_VIEW_DEDUPE_WINDOW_MS)),
                        eq(coinTransactions.reference, `ad_view_${adViewId}`),
                    ))
                    .limit(1);

                if (existing.length > 0) {
                    const todayCount = await countToday();
                    const balanceRow = await tx.select({ coins: users.coins, purchasedCoins: users.purchasedCoins })
                        .from(users).where(eq(users.id, userId)).limit(1).then(r => r[0]);
                    return {
                        status: 200,
                        body: {
                            success: true,
                            duplicate: true,
                            reward: 0,
                            adCount: todayCount,
                            adsRemaining: Math.max(0, maxPerDay - todayCount),
                            newBalance: (balanceRow?.coins || 0) + (balanceRow?.purchasedCoins || 0),
                            type,
                        },
                    };
                }
            }

            const todayCount = await countToday();
            if (todayCount >= maxPerDay) {
                return { status: 400, body: { error: 'Daily ad limit reached', adsRemaining: 0, type } };
            }

            const updated = await tx.update(users)
                .set({ coins: sql`${users.coins} + ${rewardCoins}`, updatedAt: now })
                .where(eq(users.id, userId))
                .returning({ coins: users.coins, purchasedCoins: users.purchasedCoins });
            if (!updated[0]) {
                return { status: 404, body: { error: 'User not found' } };
            }

            const newCount = todayCount + 1;
            const newBalance = (updated[0].coins || 0) + (updated[0].purchasedCoins || 0);

            await tx.insert(coinTransactions).values({
                userId,
                type: 'earn',
                amount: rewardCoins,
                description: `Cek Lainnya (${newCount}/${maxPerDay})`,
                reference: adViewId ? `ad_view_${adViewId}` : `${rewardType}_${newCount}`,
                balanceAfter: newBalance,
            });

            await tx.insert(dailyRewards).values({
                userId,
                rewardType,
                amount: rewardCoins,
            });

            return {
                status: 200,
                body: {
                    success: true,
                    reward: rewardCoins,
                    adCount: newCount,
                    adsRemaining: maxPerDay - newCount,
                    newBalance,
                    type,
                },
            };
        });

        return c.json(result.body, result.status);
    } catch (error) {
        console.error('Watch ad error:', error);
        return c.json({ error: 'Failed to reward ad watch' }, 500);
    }
};

coinsRoute.post('/watch-video', watchVideoHandler);
coinsRoute.post('/watch-ad', watchVideoHandler); // Legacy alias


// ── POST /api/coins/redeem-vip (Bypasses adblockers, legacy alias /redeem-ad-free supported) ──
export const redeemVipHandler = async (c: any) => {
    try {
        const userId = c.get('user').id;
        const { hours } = await c.req.json();
        const now = new Date();
        const db = getDb(c.env.SUPABASE_URL, c.env.SUPABASE_DB_PASSWORD);

        const pkg = AD_FREE_PACKAGES.find(p => p.hours === hours);
        if (!pkg) {
            return c.json({ error: 'Invalid package', available: AD_FREE_PACKAGES }, 400);
        }

        const user = await db.select().from(users).where(eq(users.id, userId)).limit(1).then((r: any[]) => r[0]);
        if (!user) return c.json({ error: 'User not found' }, 404);

        const totalCoins = (user.coins || 0) + (user.purchasedCoins || 0);
        if (totalCoins < pkg.coins) {
            return c.json({
                error: 'Koin tidak cukup',
                required: pkg.coins,
                current: totalCoins,
                shortfold: pkg.coins - totalCoins,
            }, 400);
        }

        // Calculate new expiry (extend if already has active ad-free)
        let newExpiry = new Date(now.getTime() + hours * 60 * 60 * 1000);
        if (user.adFreeExpiry && new Date(user.adFreeExpiry) > now) {
            // Extend from existing expiry
            newExpiry = new Date(new Date(user.adFreeExpiry).getTime() + hours * 60 * 60 * 1000);
        }

        // Priority: Deduct from purchasedCoins first, then coins (bonus)
        let remainToDeduct = pkg.coins;
        let newPurchased = user.purchasedCoins || 0;
        let newBonus = user.coins || 0;

        if (newPurchased >= remainToDeduct) {
            newPurchased -= remainToDeduct;
            remainToDeduct = 0;
        } else {
            remainToDeduct -= newPurchased;
            newPurchased = 0;
            newBonus = Math.max(0, newBonus - remainToDeduct);
        }

        // Update atomically
        await db.update(users).set({
            purchasedCoins: newPurchased,
            coins: newBonus,
            adFreeExpiry: newExpiry,
            vipStatus: true,
            vipExpiry: newExpiry,
            updatedAt: now,
        }).where(eq(users.id, userId));

        const updatedUser = await db.select({ coins: users.coins, purchasedCoins: users.purchasedCoins }).from(users).where(eq(users.id, userId)).limit(1).then(r => r[0]);
        const totalBalanceAfter = (updatedUser?.coins || 0) + (updatedUser?.purchasedCoins || 0);

        await db.insert(coinTransactions).values({
            userId,
            type: 'spend',
            amount: -pkg.coins,
            description: `Tukar VIP ${pkg.hours} Jam`,
            reference: `ad_free_${pkg.hours}h`,
            balanceAfter: totalBalanceAfter,
        });

        const totalSeconds = Math.floor((newExpiry.getTime() - now.getTime()) / 1000);
        const totalHours = Math.floor(totalSeconds / 3600);

        return c.json({
            success: true,
            package: pkg,
            newBalance: totalBalanceAfter,
            adFreeUntil: newExpiry.toISOString(),
            adFreeRemainingSeconds: totalSeconds,
            adFreeRemainingHours: totalHours,
            message: `Bebas iklan diperpanjang hingga ${newExpiry.toLocaleString('id-ID', { timeZone: 'Asia/Jakarta' })}`,
        });
    } catch (error) {
        console.error('Redeem ad-free error:', error);
        return c.json({ error: 'Failed to redeem ad-free' }, 500);
    }
};

coinsRoute.post('/redeem-vip', redeemVipHandler);
coinsRoute.post('/redeem-ad-free', redeemVipHandler); // Legacy alias

// ── GET /api/coins/history ─────────────────────────────────────────────────────
coinsRoute.get('/history', async (c) => {
    try {
        const userId = c.get('user').id;
        const page = parseInt(c.req.query('page') || '1');
        const limit = parseInt(c.req.query('limit') || '50');
        const db = getDb(c.env.SUPABASE_URL, c.env.SUPABASE_DB_PASSWORD);

        const items = await db.select()
            .from(coinTransactions)
            .where(eq(coinTransactions.userId, userId))
            .orderBy(desc(coinTransactions.createdAt))
            .limit(limit)
            .offset((page - 1) * limit);

        const totalResult = await db.select({ count: sql<number>`count(*)` })
            .from(coinTransactions)
            .where(eq(coinTransactions.userId, userId));

        return c.json({
            data: items.map(item => ({
                id: item.id,
                type: item.type,
                amount: item.amount,
                description: item.description,
                reference: item.reference,
                balanceAfter: item.balanceAfter,
                createdAt: item.createdAt,
            })),
            total: Number(totalResult[0]?.count || 0),
            page,
            limit,
        });
    } catch (error) {
        console.error('Get coin history error:', error);
        return c.json({ error: 'Failed to get coin history' }, 500);
    }
});

export default coinsRoute;
