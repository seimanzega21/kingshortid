import asyncio
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

async def inspect_children():
    p = await async_playwright().start()
    browser = await p.chromium.launch(
        headless=True,
        args=['--disable-blink-features=AutomationControlled', '--no-sandbox']
    )
    context = await browser.new_context(viewport={'width': 1280, 'height': 800})
    page = await context.new_page()
    await Stealth().apply_stealth_async(page)
    await page.goto('https://www.dracinema.com/profile?auth=login')
    await asyncio.sleep(5)

    f2_list = [f for f in page.frames if 'challenges.cloudflare.com' in f.url]
    if not f2_list:
        print("No F2")
        await browser.close()
        await p.stop()
        return

    f2 = f2_list[0]
    children = f2.child_frames
    print(f"F2 has {len(children)} child frames")

    for idx, c in enumerate(children):
        try:
            url = c.url
            print(f"Child {idx}: url={url[:60]}")
            # Check for input or checkbox
            cb = c.locator('input[type="checkbox"], label, span')
            cnt = await cb.count()
            print(f"  Elements matching checkbox/label in child {idx}: {cnt}")
            if cnt > 0:
                text = await c.evaluate("() => document.body ? document.body.innerText : ''")
                print(f"  Text in child {idx}: {repr(text)}")
                if "Verify you are human" in text or cnt > 0:
                    print(f"  CLICKING IN CHILD {idx}...")
                    await cb.first.click()
        except Exception as e:
            print(f"  Child {idx} error:", e)

    await asyncio.sleep(4)
    val = await page.evaluate("() => document.querySelector('input[name=\"cf-turnstile-response\"]')?.value")
    print("Turnstile token length after click:", len(val) if val else 0)

    await browser.close()
    await p.stop()

asyncio.run(inspect_children())
