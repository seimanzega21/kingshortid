import asyncio
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

async def get_box():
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

    rect = await page.evaluate("""() => {
        const input = document.querySelector('input[name="cf-turnstile-response"]');
        const container = input ? (input.parentElement || input) : null;
        if (!container) return null;
        const r = container.getBoundingClientRect();
        return { x: r.x, y: r.y, width: r.width, height: r.height };
    }""")
    print("Container rect:", rect)
    await browser.close()
    await p.stop()

asyncio.run(get_box())
