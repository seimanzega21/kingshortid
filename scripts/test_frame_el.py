import asyncio
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

async def get_frame_el():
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

    for f in page.frames:
        if 'challenges.cloudflare.com' in f.url:
            el = await f.frame_element()
            tag = await el.evaluate('e => ({ tag: e.tagName, id: e.id, class: e.className, style: e.style.cssText, rect: e.getBoundingClientRect() })')
            print("Frame element:", tag)
            box = await el.bounding_box()
            print("Bounding box:", box)
            print("Clicking el directly...")
            await el.click(position={'x': 25, 'y': box['height'] / 2})

    await asyncio.sleep(4)
    val = await page.evaluate("() => document.querySelector('input[name=\"cf-turnstile-response\"]')?.value")
    print("Token len after el.click():", len(val) if val else 0)

    await browser.close()
    await p.stop()

asyncio.run(get_frame_el())
