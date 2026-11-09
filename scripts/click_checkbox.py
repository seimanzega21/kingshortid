import asyncio
import json
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

async def click_checkbox():
    p = await async_playwright().start()
    browser = await p.chromium.launch(
        headless=True,
        args=['--disable-blink-features=AutomationControlled', '--no-sandbox']
    )
    context = await browser.new_context(viewport={'width': 1280, 'height': 800})
    page = await context.new_page()
    await Stealth().apply_stealth_async(page)
    await page.goto("https://www.dracinema.com/profile?auth=login")
    await asyncio.sleep(4)

    print("Clicking checkbox at (373, 556)...")
    await page.mouse.move(373, 556)
    await asyncio.sleep(0.5)
    await page.mouse.click(373, 556)
    await asyncio.sleep(4)

    # Check turnstile response input
    val = await page.evaluate("() => document.querySelector('input[name=\"cf-turnstile-response\"]')?.value")
    print("Turnstile value length after click:", len(val) if val else 0)

    await page.screenshot(path="D:/temp_scraper/after_click.png")

    if val:
        print("TOKEN OBTAINED!")
        print("Token preview:", val[:40])
        # Now fill email and password and submit
        await page.fill('input[type="email"]', 'manjhega@gmail.com')
        await page.fill('input[type="password"]', 'seiman21')
        await page.click('button[type="submit"]')
        await asyncio.sleep(4)

        status = await page.evaluate("""async () => {
            const res = await fetch('/api/user-status', { headers: { 'X-API-Key': 'xb3MdwdLrZrpaDXvrLLwfP==' } });
            return await res.json();
        }""")
        print("User status:", status)

        cookies = await context.cookies()
        dracinema_cookies = {c['name']: c['value'] for c in cookies if 'dracinema' in c['domain']}
        with open("D:/temp_scraper/dracinema_vip_cookies.json", "w", encoding="utf-8") as f:
            json.dump(dracinema_cookies, f, indent=2)
        print("Saved cookies successfully!")

    await browser.close()
    await p.stop()

asyncio.run(click_checkbox())
