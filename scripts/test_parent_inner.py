import asyncio
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

async def inspect_parent():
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

    res = await page.evaluate("""() => {
        const inp = document.querySelector('input[name="cf-turnstile-response"]');
        return {
            parentHTML: inp ? inp.parentElement.outerHTML : 'none',
            prevElemHTML: inp && inp.previousElementSibling ? inp.previousElementSibling.outerHTML : 'none'
        };
    }""")
    print("Parent outerHTML:", res["parentHTML"])
    print("PrevElem outerHTML:", res["prevElemHTML"])
    await browser.close()
    await p.stop()

asyncio.run(inspect_parent())
