import asyncio
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

async def screenshot_turnstile():
    p = await async_playwright().start()
    browser = await p.chromium.launch(
        headless=True,
        args=['--disable-blink-features=AutomationControlled', '--no-sandbox']
    )
    context = await browser.new_context(viewport={'width': 1280, 'height': 800})
    page = await context.new_page()
    await Stealth().apply_stealth_async(page)
    await page.goto("https://www.dracinema.com/profile?auth=login")
    await asyncio.sleep(5)
    await page.screenshot(path="D:/temp_scraper/turnstile_view.png", full_page=True)
    print("Screenshot saved")
    await browser.close()
    await p.stop()

asyncio.run(screenshot_turnstile())
