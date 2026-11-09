import asyncio
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

async def test_ifr():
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

    try:
        # Check all iframes matching cloudflare
        loc = page.frame_locator('iframe[src*="cloudflare"]')
        body = loc.locator('body')
        await body.wait_for(timeout=5000)
        print("Found CF body inside frame_locator! Clicking...")
        await body.click(position={'x': 28, 'y': 28})
        print("Clicked!")
    except Exception as e:
        print("Error:", e)

    for i in range(15):
        val = await page.evaluate('() => document.querySelector("input[name=\'cf-turnstile-response\']")?.value')
        print(f"[{i}s] Token: {len(val) if val else 0}")
        if val:
            print("SOLVED! Token:", val[:50])
            break
        await asyncio.sleep(1)

    await page.screenshot(path="D:/temp_scraper/cf_click_result.png")
    await browser.close()
    await p.stop()

asyncio.run(test_ifr())
