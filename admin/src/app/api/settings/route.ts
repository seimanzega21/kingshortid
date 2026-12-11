import { NextRequest, NextResponse } from 'next/server';
import prisma from '@/lib/prisma';

const DEFAULT_SETTINGS = {
    // Basic
    appName: 'KingShort',
    appDescription: 'Platform Drama Pendek Terbaik',
    maintenanceMode: false,
    registrationsOpen: true,

    // Localization
    currency: 'IDR',
    language: 'id',

    // Legal & Contact
    termsUrl: 'https://api.shortlovers.id/terms',
    privacyUrl: 'https://api.shortlovers.id/privacy',
    contactEmail: 'support@kingshort.id',
    contactPhone: '',

    // Security
    maxLoginAttempts: 5,
    sessionTimeout: 24,
    twoFactorEnabled: false,

    // Banners & Landing
    bannerMode: 'auto',
    bannerRotationDays: 2,
    landingTheme: 'gold',

    // Ads
    adsEnabled: true,
    adsBannerEnabled: true,
    adsInterstitialEnabled: true,
    adsRewardedEnabled: true,
    adsFrequency: 5,
    maxDailyAds: 10,
    interstitialCloseDelay: 5,
    rewardedCoinsAmount: 10,
    bannerPosition: 'bottom',
    adUnitBanner: 'ca-app-pub-6488135194537188/9618189192',
    adUnitInterstitial: 'ca-app-pub-6488135194537188/4043621823',
    adUnitRewarded: 'ca-app-pub-6488135194537188/1033626745',
};

// GET /api/settings
export async function GET() {
    try {
        const rows = await prisma.appSettings.findMany();
        const settings: Record<string, string> = {};
        for (const row of rows) {
            settings[row.key] = row.value ?? '';
        }

        return NextResponse.json({
            ...DEFAULT_SETTINGS,
            ...settings,
            maintenanceMode: settings.maintenanceMode === 'true',
            registrationsOpen: settings.registrationsOpen !== 'false',
            twoFactorEnabled: settings.twoFactorEnabled === 'true',
            maxLoginAttempts: parseInt(settings.maxLoginAttempts || '5', 10),
            sessionTimeout: parseInt(settings.sessionTimeout || '24', 10),
            bannerRotationDays: parseInt(settings.bannerRotationDays || '2', 10),
            adsEnabled: settings.adsEnabled !== 'false',
            adsBannerEnabled: settings.adsBannerEnabled !== 'false',
            adsInterstitialEnabled: settings.adsInterstitialEnabled !== 'false',
            adsRewardedEnabled: settings.adsRewardedEnabled !== 'false',
            adsFrequency: parseInt(settings.adsFrequency || '5', 10),
            maxDailyAds: parseInt(settings.maxDailyAds || '10', 10),
            interstitialCloseDelay: parseInt(settings.interstitialCloseDelay || '5', 10),
            rewardedCoinsAmount: parseInt(settings.rewardedCoinsAmount || '10', 10),
        });
    } catch (error) {
        console.error('Settings GET Error:', error);
        return NextResponse.json(DEFAULT_SETTINGS, { status: 500 });
    }
}

// POST /api/settings
export async function POST(request: NextRequest) {
    try {
        const body = await request.json();
        const now = Math.floor(Date.now() / 1000);

        const updates = [];
        for (const key of Object.keys(DEFAULT_SETTINGS)) {
            if (body[key] !== undefined) {
                updates.push(
                    prisma.appSettings.upsert({
                        where: { key },
                        update: { value: String(body[key]), updatedAt: now },
                        create: { key, value: String(body[key]), updatedAt: now },
                    })
                );
            }
        }

        await prisma.$transaction(updates);
        return NextResponse.json({ success: true, message: 'Settings saved' });
    } catch (error) {
        console.error('Settings POST Error:', error);
        return NextResponse.json({ message: 'Failed to save settings' }, { status: 500 });
    }
}
