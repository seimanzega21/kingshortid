import { Hono } from 'hono';
import { eq, and, like } from 'drizzle-orm';
import bcrypt from 'bcryptjs';
import { getDb } from '../db';
import { users, coinTransactions } from '../db/schema';
import { Env, generateToken, getAuthUser, requireAuth } from '../middleware/auth';

const auth = new Hono<Env>();

// POST /api/auth/login
auth.post('/login', async (c) => {
    try {
        const { email, password } = await c.req.json();
        const db = getDb(c.env.SUPABASE_URL, c.env.SUPABASE_DB_PASSWORD);

        const user = await db.select().from(users).where(eq(users.email, email)).limit(1).then((r: any[]) => r[0]);
        if (!user) return c.json({ message: 'User tidak ditemukan' }, 401);
        if (!user.isActive) return c.json({ message: 'Akun dinonaktifkan' }, 403);
        if (!user.password) return c.json({ message: 'Login method tidak valid' }, 401);

        const isValid = await bcrypt.compare(password, user.password);
        if (!isValid) return c.json({ message: 'Password salah' }, 401);

        const token = await generateToken(c, { id: user.id, role: user.role });

        const { password: _, ...userWithoutPassword } = user;
        return c.json({
            token,
            user: {
                ...userWithoutPassword,
                coins: user.coins,
                vipStatus: user.vipStatus,
                vipExpiry: user.vipExpiry,
            },
        });
    } catch (error) {
        console.error('Login error:', error);
        return c.json({ message: 'Login Error' }, 500);
    }
});

// POST /api/auth/register
auth.post('/register', async (c) => {
    try {
        const { name, email, password } = await c.req.json();
        const db = getDb(c.env.SUPABASE_URL, c.env.SUPABASE_DB_PASSWORD);

        if (!name || !email || !password) {
            return c.json({ message: 'Name, email and password are required' }, 400);
        }

        if (password.length < 6) {
            return c.json({ message: 'Password minimal 6 karakter' }, 400);
        }

        const existing = await db.select().from(users).where(eq(users.email, email)).limit(1).then((r: any[]) => r[0]);
        if (existing) return c.json({ message: 'Email sudah terdaftar' }, 400);

        const hashedPassword = await bcrypt.hash(password, 10);
        const numericId = Math.floor(10000000000 + Math.random() * 90000000000).toString();

        const [user] = await db.insert(users).values({
            name,
            email,
            password: hashedPassword,
            provider: 'local',
            guestId: numericId,
            isGuest: false,
            coins: 200,
        }).returning();

        await db.insert(coinTransactions).values({
            userId: user.id,
            type: 'bonus',
            amount: 200,
            description: 'Registration bonus',
            balanceAfter: 200,
        });

        const token = await generateToken(c, { id: user.id, role: user.role });
        const { password: _, ...userWithoutPassword } = user;

        return c.json({ token, user: userWithoutPassword }, 201);
    } catch (error) {
        console.error('Register error:', error);
        return c.json({ message: 'Registration failed' }, 500);
    }
});

// GET /api/auth/me
auth.get('/me', async (c) => {
    try {
        const user = await getAuthUser(c);
        if (!user) return c.json({ error: 'Unauthorized' }, 401);

        // Fire-and-forget: touch lastSeen for online tracking + updatedAt
        const db = getDb(c.env.SUPABASE_URL, c.env.SUPABASE_DB_PASSWORD);
        db.update(users).set({ lastSeen: new Date(), updatedAt: new Date() }).where(eq(users.id, user.id)).catch(() => { });

        const { password: _, ...userWithoutPassword } = user;
        // Expose totalCoins (coins + purchasedCoins) as unified balance
        const totalCoins = (user.coins || 0) + (user.purchasedCoins || 0);
        return c.json({ ...userWithoutPassword, coins: totalCoins });
    } catch (error) {
        console.error('Get me error:', error);
        return c.json({ error: 'Failed to get user' }, 500);
    }
});

// PUT /api/auth/me - Update profile
auth.put('/me', requireAuth, async (c) => {
    try {
        const user = c.get('user');
        const { name, avatar, currentPassword, newPassword } = await c.req.json();
        const db = getDb(c.env.SUPABASE_URL, c.env.SUPABASE_DB_PASSWORD);

        const updateData: Record<string, any> = {};
        if (name) updateData.name = name;
        if (avatar !== undefined) updateData.avatar = avatar;

        if (newPassword) {
            if (!currentPassword) {
                return c.json({ message: 'Password saat ini diperlukan' }, 400);
            }
            if (!user.password) {
                return c.json({ message: 'Akun ini tidak menggunakan password' }, 400);
            }
            const isValid = await bcrypt.compare(currentPassword, user.password);
            if (!isValid) {
                return c.json({ message: 'Password saat ini salah' }, 400);
            }
            updateData.password = await bcrypt.hash(newPassword, 10);
        }

        if (Object.keys(updateData).length === 0) {
            return c.json({ message: 'Tidak ada data yang diubah' }, 400);
        }

        updateData.updatedAt = new Date();

        const [updatedUser] = await db.update(users)
            .set(updateData)
            .where(eq(users.id, user.id))
            .returning();

        const { password: _, ...userWithoutPassword } = updatedUser;
        return c.json({ user: userWithoutPassword, message: 'Profil berhasil diperbarui' });
    } catch (error) {
        console.error('Update profile error:', error);
        return c.json({ message: 'Gagal memperbarui profil' }, 500);
    }
});

// POST /api/auth/guest
auth.post('/guest', async (c) => {
    try {
        const { deviceId, deviceName } = await c.req.json().catch(() => ({}));
        const db = getDb(c.env.SUPABASE_URL, c.env.SUPABASE_DB_PASSWORD);
        
        // Date formatting: YYMMDD
        const now = new Date();
        const year = now.getFullYear().toString().slice(2);
        const month = String(now.getMonth() + 1).padStart(2, '0');
        const day = String(now.getDate()).padStart(2, '0');
        const dateStr = `${year}${month}${day}`;

        // Device name formatting: lowercase alphanumeric
        const cleanDeviceName = (deviceName || 'device').toLowerCase().replace(/[^a-z0-9]/g, '');

        const emailPrefix = `guest.${cleanDeviceName}_${dateStr}_`;
        
        // Find existing guests today to determine sequence
        const existingToday = await db.select()
            .from(users)
            .where(like(users.email, `${emailPrefix}%`));
            
        const sequence = (existingToday.length + 1).toString().padStart(4, '0');
        
        const guestEmail = `${emailPrefix}${sequence}@kingshort.local`;
        const guestId = Math.floor(10000000000 + Math.random() * 90000000000).toString();

        const [user] = await db.insert(users).values({
            email: guestEmail,
            name: `Penonton ${guestId.slice(-4)}`,
            provider: 'guest',
            guestId,
            isGuest: true,
            coins: 50,
        }).returning();

        await db.insert(coinTransactions).values({
            userId: user.id,
            type: 'bonus',
            amount: 50,
            description: 'Guest welcome bonus',
            balanceAfter: 50,
        });

        const token = await generateToken(c, { id: user.id, role: user.role });

        // Fire-and-forget: heartbeat for "Online" tracking
        db.update(users).set({ updatedAt: new Date() }).where(eq(users.id, user.id)).catch(() => { });

        return c.json({
            token,
            user: {
                id: user.id,
                guestId: user.guestId,
                name: user.name,
                isGuest: true,
                coins: user.coins,
                vipStatus: user.vipStatus,
            },
        });
    } catch (error) {
        console.error('Guest registration error:', error);
        return c.json({ message: 'Failed to create guest account' }, 500);
    }
});

// POST /api/auth/upgrade
auth.post('/upgrade', requireAuth, async (c) => {
    try {
        const user = c.get('user');
        const db = getDb(c.env.SUPABASE_URL, c.env.SUPABASE_DB_PASSWORD);

        if (!user.isGuest) {
            return c.json({ message: 'Account is already upgraded' }, 400);
        }

        const { name, email, password } = await c.req.json();

        if (!name || !email || !password) {
            return c.json({ message: 'Name, email and password are required' }, 400);
        }

        const existing = await db.select().from(users).where(eq(users.email, email)).limit(1).then((r: any[]) => r[0]);
        if (existing) return c.json({ message: 'Email sudah terdaftar' }, 400);

        const hashedPassword = await bcrypt.hash(password, 10);

        const [updatedUser] = await db.update(users)
            .set({
                name,
                email,
                password: hashedPassword,
                provider: 'local',
                isGuest: false,
                coins: user.coins + 50,
                updatedAt: new Date(),
            })
            .where(eq(users.id, user.id))
            .returning();

        await db.insert(coinTransactions).values({
            userId: updatedUser.id,
            type: 'bonus',
            amount: 50,
            description: 'Account upgrade bonus',
            balanceAfter: updatedUser.coins,
        });

        const token = await generateToken(c, { id: updatedUser.id, role: updatedUser.role });
        const { password: _, ...userWithoutPassword } = updatedUser;

        return c.json({
            token,
            user: userWithoutPassword,
            message: 'Account upgraded successfully',
        });
    } catch (error) {
        console.error('Upgrade error:', error);
        return c.json({ message: 'Failed to upgrade account' }, 500);
    }
});

const ALLOWED_GOOGLE_CLIENT_IDS = new Set([
    '792703614360-otv4rv6t9t2f01bveci47nn8t5h01q0q.apps.googleusercontent.com', // Android
    '792703614360-hh4e7ks8fttkqmdevrg6c8d3eif5dp9n.apps.googleusercontent.com', // Web
]);

// POST /api/auth/google
auth.post('/google', async (c) => {
    try {
        const { idToken, accessToken } = await c.req.json();
        if (!idToken && !accessToken) return c.json({ message: 'idToken atau accessToken diperlukan' }, 400);

        let googleUser: { sub: string; email: string; name: string; picture: string };

        if (idToken) {
            // Verify Google ID token & audience (prevents token substitution from other Google apps)
            const googleRes = await fetch(`https://oauth2.googleapis.com/tokeninfo?id_token=${encodeURIComponent(idToken)}`);
            if (!googleRes.ok) return c.json({ message: 'Token Google tidak valid' }, 401);
            const info = await googleRes.json() as any;
            if (!info.aud || !ALLOWED_GOOGLE_CLIENT_IDS.has(info.aud)) {
                return c.json({ message: 'Token Google tidak sesuai aplikasi' }, 401);
            }
            if (info.email_verified !== true && info.email_verified !== 'true') {
                return c.json({ message: 'Email Google belum terverifikasi' }, 401);
            }
            googleUser = info;
        } else {
            // Verify access token audience before trusting userinfo
            const tokenInfoRes = await fetch(`https://oauth2.googleapis.com/tokeninfo?access_token=${encodeURIComponent(accessToken)}`);
            if (!tokenInfoRes.ok) return c.json({ message: 'Token Google tidak valid' }, 401);
            const tokenInfo = await tokenInfoRes.json() as any;
            if (!tokenInfo.aud || !ALLOWED_GOOGLE_CLIENT_IDS.has(tokenInfo.aud)) {
                return c.json({ message: 'Token Google tidak sesuai aplikasi' }, 401);
            }

            const googleRes = await fetch('https://www.googleapis.com/userinfo/v2/me', {
                headers: { Authorization: `Bearer ${accessToken}` },
            });
            if (!googleRes.ok) return c.json({ message: 'Token Google tidak valid' }, 401);
            const info = await googleRes.json() as any;
            googleUser = { sub: info.id, email: info.email, name: info.name, picture: info.picture };
        }
        const { sub: googleId, email, name, picture } = googleUser;
        if (!email) return c.json({ message: 'Email tidak ditemukan di akun Google' }, 400);

        const db = getDb(c.env.SUPABASE_URL, c.env.SUPABASE_DB_PASSWORD);

        // Check existing user by email or providerId
        let user = await db.select().from(users).where(eq(users.email, email)).limit(1).then((r: any[]) => r[0]);

        if (user) {
            // Link Google to existing local account
            if (user.provider === 'local' || !user.providerId) {
                [user] = await db.update(users)
                    .set({ provider: 'google', providerId: googleId, avatar: user.avatar || picture || null, updatedAt: new Date() })
                    .where(eq(users.id, user.id))
                    .returning();
            }
            if (!user.isActive) return c.json({ message: 'Akun dinonaktifkan' }, 403);
        } else {
            // Create new user
            const numericId = Math.floor(10000000000 + Math.random() * 90000000000).toString();
            [user] = await db.insert(users).values({
                email,
                name: name || email.split('@')[0],
                avatar: picture || null,
                provider: 'google',
                providerId: googleId,
                guestId: numericId,
                isGuest: false,
                coins: 200,
            }).returning();

            await db.insert(coinTransactions).values({
                userId: user.id,
                type: 'bonus',
                amount: 200,
                description: 'Bonus registrasi Google',
                balanceAfter: 200,
            });
        }

        const token = await generateToken(c, { id: user.id, role: user.role });

        // Fire-and-forget: heartbeat for "Online" tracking
        db.update(users).set({ lastSeen: new Date(), updatedAt: new Date() }).where(eq(users.id, user.id)).catch(() => { });
        const { password: _, ...userWithoutPassword } = user;

        return c.json({ token, user: { ...userWithoutPassword, coins: user.coins, vipStatus: user.vipStatus, vipExpiry: user.vipExpiry } });
    } catch (error) {
        console.error('Google auth error:', error);
        return c.json({ message: 'Login Google gagal' }, 500);
    }
});



let cachedRcProjectId: string | null = null;

async function getRevenueCatProjectId(secretKey: string): Promise<string | null> {
    if (cachedRcProjectId) return cachedRcProjectId;
    try {
        const res = await fetch('https://api.revenuecat.com/v2/projects', {
            headers: { Authorization: `Bearer ${secretKey}`, Accept: 'application/json' },
        });
        if (res.ok) {
            const data = await res.json() as any;
            const id = data?.items?.[0]?.id;
            if (typeof id === 'string' && id.length > 0) {
                cachedRcProjectId = id;
                return id;
            }
        }
    } catch {
        // Fall through to default project ID
    }
    return 'proj0b2f9dbf';
}

async function verifyRevenueCatActiveVip(
    userId: string,
    secretKey: string
): Promise<{ active: boolean; expiry: Date | null } | { error: string }> {
    const encodedId = encodeURIComponent(userId);

    // 1. Try RevenueCat REST API v2 (auto-discovers proj... ID for sk_ v2 keys)
    const projectId = await getRevenueCatProjectId(secretKey);
    const v2Url = `https://api.revenuecat.com/v2/projects/${projectId}/customers/${encodedId}/active_entitlements`;
    const v2Res = await fetch(v2Url, {
        headers: { Authorization: `Bearer ${secretKey}`, Accept: 'application/json' },
    });

    if (v2Res.ok) {
        const data = await v2Res.json() as any;
        const items: any[] = Array.isArray(data?.items) ? data.items : [];
        if (items.length === 0) return { active: false, expiry: null };

        let latestMs = 0;
        let hasLifetime = false;
        for (const item of items) {
            if (item.expires_at == null) {
                hasLifetime = true;
            } else {
                const ms = typeof item.expires_at === 'number' ? item.expires_at : new Date(item.expires_at).getTime();
                if (!isNaN(ms) && ms > latestMs) latestMs = ms;
            }
        }
        if (hasLifetime) return { active: true, expiry: new Date(Date.now() + 365 * 24 * 60 * 60 * 1000) };
        if (latestMs > Date.now()) return { active: true, expiry: new Date(latestMs) };
        return { active: false, expiry: null };
    }

    if (v2Res.status === 404) {
        return { active: false, expiry: null };
    }

    // 2. Fallback to RevenueCat REST API v1 if a v1 secret key is configured
    if (v2Res.status === 401 || v2Res.status === 403) {
        const v1Res = await fetch(`https://api.revenuecat.com/v1/subscribers/${encodedId}`, {
            headers: { Authorization: `Bearer ${secretKey}`, Accept: 'application/json' },
        });
        if (v1Res.status === 404) return { active: false, expiry: null };
        if (v1Res.ok) {
            const data = await v1Res.json() as any;
            const ent = data?.subscriber?.entitlements?.premium;
            if (!ent) return { active: false, expiry: null };
            if (!ent.expires_date) return { active: true, expiry: new Date(Date.now() + 365 * 24 * 60 * 60 * 1000) };
            const exp = new Date(ent.expires_date);
            if (!isNaN(exp.getTime()) && exp.getTime() > Date.now()) {
                return { active: true, expiry: exp };
            }
            return { active: false, expiry: null };
        }
    }

    return { error: `RevenueCat verification failed (${v2Res.status})` };
}

// POST /api/auth/sync-subscription — Server-verified via RevenueCat (never trusts client expiryDate)
auth.post('/sync-subscription', requireAuth, async (c) => {
    try {
        const user = c.get('user');
        const rcSecretKey = c.env.REVENUECAT_SECRET_KEY;

        if (!rcSecretKey) {
            console.error('sync-subscription: REVENUECAT_SECRET_KEY is not configured');
            return c.json({ message: 'Subscription verification unavailable' }, 503);
        }

        const verification = await verifyRevenueCatActiveVip(user.id, rcSecretKey);
        if ('error' in verification) {
            console.error('sync-subscription verification error:', verification.error);
            return c.json({ message: 'Failed to verify subscription with RevenueCat' }, 502);
        }

        if (!verification.active || !verification.expiry) {
            return c.json({ message: 'No active VIP subscription found' }, 403);
        }

        const db = getDb(c.env.SUPABASE_URL, c.env.SUPABASE_DB_PASSWORD);
        const [updated] = await db.update(users)
            .set({
                vipStatus: true,
                vipExpiry: verification.expiry,
                updatedAt: new Date(),
            })
            .where(eq(users.id, user.id))
            .returning();

        const { password: _, ...userWithoutPassword } = updated;
        return c.json({
            vipStatus: true,
            vipExpiry: verification.expiry,
            user: userWithoutPassword,
        });
    } catch (error) {
        console.error('Sync subscription error:', error);
        return c.json({ message: 'Failed to sync subscription' }, 500);
    }
});

export default auth;
