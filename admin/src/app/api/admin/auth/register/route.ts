import { NextResponse } from 'next/server';

// POST /api/admin/auth/register — Disabled to prevent unauthorized admin account creation
export async function POST() {
    return NextResponse.json(
        { message: 'Admin registration is disabled.' },
        { status: 403 }
    );
}
