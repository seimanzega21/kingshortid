import asyncio
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

async def test_nested():
    p = await async_playwright().start()
    browser = await p.chromium.launch(
        headless=True,
        args=['--disable-blink-features=AutomationControlled', '--no-sandbox']
    )
    context = await browser.new_context(viewport={'width': 1280, 'height': 800})
    page = await context.new_page()
    await Stealth().apply_stealth_async(page)
    await page.goto('https://www.dracinema.com/profile?auth=login')
    await asyncio.sleep(4)

    for i, f in enumerate(page.frames):
        print(f"Frame {i}: url={f.url[:60]}, children={len(f.child_frames)}")
        for j, cf in enumerate(f.child_frames):
            print(f"  Child {j}: {cf.url[:60]}")
            tags = await cf.evaluate("() => Array.from(document.querySelectorAll('*')).map(e => e.tagName + '.' + e.className)")
            print(f"  Child {j} elems:", tags[:10])
            cb = cf.locator('input[type="checkbox"], #challenge-stage, label')
            if await cb.count() > 0:
                print("  FOUND CHECKBOX IN CHILD FRAME! Clicking...")
                await cb.first.click()

    await asyncio.sleep(4)
    val = await page.evaluate("() => document.querySelector('input[name=\"cf-turnstile-response\"]')?.value")
    print("Token length after click:", len(val) if val else 0)

    await browser.close()
    await p.stop()

asyncio.run(test_nested())
