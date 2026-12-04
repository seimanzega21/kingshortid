# KingShortID Project Hardening & Cleanup Plan

## Overview
Prioritas perbaikan dimulai dari **P0 (Keamanan & Bug Pembayaran Kritis)** karena berdampak langsung pada kebocoran kredensial dan kegagalan webhook top-up/VIP di deployment VPS, dilanjutkan **P1 (Sinkronisasi Schema DB & Versi Mobile)**, dan **P2 (Kebersihan Workspace & Verifikasi Build)**.

## Project Type
Multi-component: **BACKEND** (`cf-backend`), **WEB** (`admin`, `app`), and **MOBILE** (`mobile`).

## Success Criteria
- Tidak ada secret produksi yang hardcoded di `cf-backend/wrangler.toml` atau fallback JWT tidak aman di `cf-backend/src/middleware/auth.ts`.
- Endpoint webhook RevenueCat & Midtrans di mode VPS (`index-vps.ts`) menerima seluruh env variable yang dibutuhkan.
- Cookie sesi admin (`admin/src/middleware.ts`) aman di production HTTPS.
- Schema Drizzle & Prisma serta versi aplikasi mobile konsisten.
- Root workspace rapi dan semua subproyek lolos typecheck/lint/build.

## File Structure (Scope Perubahan)
- `cf-backend/wrangler.toml`, `cf-backend/.env.example`, `cf-backend/coolify.json`
- `cf-backend/src/env.ts`, `cf-backend/src/index-vps.ts`, `cf-backend/src/middleware/auth.ts`
- `admin/src/middleware.ts`
- `admin/prisma/schema.prisma`, `cf-backend/src/db/schema.ts`
- `mobile/app.json`, `mobile/package.json`, `mobile/config.ts`

---

## Task Breakdown

### P0 — Keamanan & Bug Pembayaran (Paling Penting)
- [x] **T1: Hapus hardcoded secrets di `cf-backend/wrangler.toml`**
  - Agent: `security-auditor` | Skill: `vulnerability-scanner`
  - Input: `cf-backend/wrangler.toml` baris 6–13
  - Output: Pindahkan nilai sensitif (`JWT_SECRET`, `ADMIN_API_KEY`, `SUPABASE_DB_PASSWORD`, `REVENUECAT_WEBHOOK_SECRET`, `REVENUECAT_SECRET_KEY`) ke Wrangler Secrets / env produksi dan sisakan komentar panduan di `wrangler.toml` (**catatan**: rotasi kunci-kunci lama jika repo pernah di-push ke remote).
  - Verify: Tidak ada secret plaintext di `wrangler.toml`.

- [x] **T2: Perbaiki missing RevenueCat env di VPS entrypoint (`cf-backend`)**
  - Agent: `backend-specialist` | Skill: `nodejs-best-practices`
  - Input: `cf-backend/src/env.ts`, `cf-backend/src/index-vps.ts`, `cf-backend/.env.example`, `cf-backend/coolify.json`, `cf-backend/src/routes/webhooks.ts`, `cf-backend/src/routes/coins.ts`
  - Output: Tambahkan `REVENUECAT_WEBHOOK_SECRET` dan `REVENUECAT_SECRET_KEY` ke `serverEnv` (`env.ts`), `VpsEnv` & middleware injeksi (`index-vps.ts`), fail-closed guard 500 jika `REVENUECAT_WEBHOOK_SECRET` / `MIDTRANS_SERVER_KEY` kosong, hapus debug log 10 karakter pertama `MIDTRANS_SERVER_KEY` di `coins.ts`, dan dokumentasikan `REVENUECAT_*` / `MIDTRANS_*` di `.env.example` dan `coolify.json`.
  - Verify: Dicek via inspection; typecheck runtime perlu dijalankan di mesin dengan `bun`/`node` terpasang.

- [x] **T3: Hapus fallback JWT secret & perketat cookie admin**
  - Agent: `security-auditor` | Skill: `vulnerability-scanner`
  - Input: `cf-backend/src/middleware/auth.ts` (`getSecret`), `admin/src/middleware.ts` (`renewedToken` cookie)
  - Output: Wajibkan `c.env.JWT_SECRET` ada (lempar error jika kosong, tanpa `'fallback-secret-key'`), dan ubah `secure: process.env.NODE_ENV === 'production'` pada cookie `admin_token`.
  - Verify: Dicek via inspection (`admin_token` di route lain juga dicek).

- [x] **T3b: Perbaiki bug cek saldo Redeem VIP & bersihkan kode tidak terpakai (`cf-backend`)**
  - Agent: `backend-specialist`, `security-auditor` | Skill: `nodejs-best-practices`
  - Input: `cf-backend/src/routes/coins.ts`, `cf-backend/src/routes/webhooks.ts`, `cf-backend/src/env.ts`, `cf-backend/src/index-vps.ts`, `cf-backend/src/middleware/auth.ts`, `cf-backend/wrangler.toml`, `cf-backend/.env.example`, `cf-backend/coolify.json`
  - Output: Perbaiki pengecekan saldo `redeemVipHandler` menjadi `totalCoins = coins + purchasedCoins`; hapus total kode Midtrans yang tidak dipakai (`POST /api/coins/topup`, `POST /api/webhooks/midtrans`, `MIDTRANS_*` env) serta hapus endpoint migrasi VIP lama (`POST /api/coins/fix-vip-status`, `POST /api/coins/migrate-vip`).
  - Verify: Zero referensi Midtrans/migrasi VIP di `cf-backend`, `mobile`, `admin`, `app`; `coolify.json` valid JSON.

### P1 — Konsistensi Schema DB & Konfigurasi Mobile
- [x] **T4: Audit & sinkronkan perbedaan schema Prisma vs Drizzle**
  - Agent: `database-architect` | Skill: `database-design`
  - Input: `admin/prisma/schema.prisma` dan `cf-backend/src/db/schema.ts`
  - Output: Samakan default `User.coins` ke `200`, tambahkan field Drizzle yang hilang di Prisma (`adFreeExpiry`, `deviceFingerprint`, `providerName`, `sourceMovieId`, `realViews`, `sourceEpisodeId`, model `Feedback`), dan tambahkan `appSettings` ke Drizzle `schema.ts`. Perbedaan tipe historis (`dramas.genres/tag_list/cast` `String[]` vs `jsonb`, `watch_history` unique index, `notifications.data` `Json?` vs `text`, `episodes.video_url` nullable) dicatat untuk verifikasi langsung terhadap kolom PostgreSQL sebelum diubah.
  - Verify: Kedua schema sinkron untuk kolom aman; jalankan `npx prisma generate` di `admin/` sebelum build.

- [x] **T5: Samakan versi aplikasi di `mobile/`**
  - Agent: `mobile-developer` | Skill: `mobile-design`
  - Input: `mobile/app.json`, `mobile/package.json`, `mobile/config.ts`, `mobile/android/app/build.gradle`
  - Output: Seragamkan `version` / `APP_VERSION` di `mobile/package.json` dan `mobile/config.ts` ke `1.0.8` (sama dengan `app.json`). `mobile/android/app/build.gradle` (`1.2.5` / `versionCode 76` + hardcoded signing password) tercatat sebagai file gitignored hasil prebuild lama.
  - Verify: `mobile/app.json`, `mobile/package.json`, dan `mobile/config.ts` semuanya `1.0.8`.

### P2 — Kebersihan Workspace
- [x] **T6: Arsipkan/bersihkan folder `temp_*` dan script ad-hoc**
  - Agent: `devops-engineer` | Skill: `clean-code`
  - Input: 54 folder `temp_*`, file media uji (`.mp4`, `.jpg`), log tunnel, script `test_*`/`check_*`, dan folder/dokumen legacy di root
  - Output: 33 folder `temp_*` kosong & `__pycache__` dihapus; 444 script/data ad-hoc, `scratch/`, `hybrid_streaming_v2/`, `backend/`, `railway.toml`, dokumen status lama, 21 `temp_*` non-kosong, dan 53 file debug diarsipkan ke `_archive_workspace/` (ditambahkan ke `.gitignore`).
  - Verify: Root directory menyisakan proyek inti, aset kerja, `.gitignore`, `README.md`, dan `project-hardening-plan.md`.

---

## Phase X — Verification
- [x] Hapus permanen item terkonfirmasi (`mobile/app-release-v*.aab`, `mobile/*.log`, `mobile/app/(tabs)/home.tsx.backup`, `_archive_workspace/temp_and_debug`, `_archive_workspace/old_docs_and_legacy`, `.wrangler/` — total 902.12 MB dibebaskan).
- [x] Verifikasi statis: `wrangler.toml` bersih dari secret, `fallback-secret-key` & debug log key dihapus, `REVENUECAT_*` terpasang di `env.ts` & `index-vps.ts`, JSON valid (`coolify.json`, `mobile/package.json`, `mobile/app.json`), dan versi mobile seragam `1.0.8`.
- [ ] *(Jalankan di mesin lokal/VPS)* `python .agent/scripts/checklist.py .`
- [ ] *(Jalankan di mesin lokal/VPS)* `cd admin && npx prisma generate && npm run lint && npm run build`
- [ ] *(Jalankan di mesin lokal/VPS)* `cd cf-backend && bun x tsc --noEmit` (atau `npx tsc --noEmit`) serta uji webhook RevenueCat/Midtrans di `.env.production` / Coolify.
