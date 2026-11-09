import asyncio
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

async def test_frame_locator():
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

    for i, frame in enumerate(page.frames):
        print(f"Frame {i}: {frame.url[:80]}")
        if 'challenges.cloudflare.com' in frame.url:
            print("Found CF frame!")
            try:
                content = await frame.content()
                print("Content length:", len(content))
                # Print all elements inside the frame
                tags = await frame.evaluate("() => Array.from(document.querySelectorAll('*')).map(e => e.tagName + '.' + e.className)")
                print("Elements in frame:", tags[:15])

                # Click on the stage or checkbox
                target = frame.locator('#challenge-stage, input[type="checkbox"], label')
                if await target.count() > 0:
                    print("Clicking target in frame...")
                    await target.first.click()
            except Exception as e:
                print("Error in frame:", e)

    await asyncio.sleep(4)
    val = await page.evaluate("() => document.querySelector('input[name=\"cf-turnstile-response\"]')?.value")
    print("Turnstile token length:", len(val) if val else 0)

    await browser.close()
    await p.stop()

asyncio.run(test_frame_locator())
