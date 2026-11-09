import asyncio
import json
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

async def solve_and_login():
    p = await async_playwright().start()
    browser = await p.chromium.launch(
        headless=True,
        args=['--disable-blink-features=AutomationControlled', '--no-sandbox']
    )
    context = await browser.new_context(viewport={'width': 1280, 'height': 800})
    page = await context.new_page()
    await Stealth().apply_stealth_async(page)

    print("Navigating to login page...")
    await page.goto("https://www.dracinema.com/profile?auth=login")
    await asyncio.sleep(4)

    print("Filling credentials...")
    await page.fill('input[type="email"]', 'manjhega@gmail.com')
    await page.fill('input[type="password"]', 'seiman21')
    await asyncio.sleep(1)

    print("Moving mouse to Turnstile checkbox at (475, 436)...")
    await page.mouse.move(475, 436)
    await asyncio.sleep(0.3)
    await page.mouse.click(475, 436)
    print("Clicked checkbox!")

    # Wait for turnstile value
    token = None
    for i in range(15):
        val = await page.evaluate("() => document.querySelector('input[name=\"cf-turnstile-response\"]')?.value")
        disabled = await page.evaluate("() => document.querySelector('button[type=\"submit\"]')?.disabled")
        print(f"[{i}s] Turnstile token len: {len(val) if val else 0}, Submit disabled: {disabled}")
        if val and not disabled:
            token = val
            break
        await asyncio.sleep(1)

    await page.screenshot(path="D:/temp_scraper/after_click_check.png")

    if token:
        print("TURNSTILE SOLVED!")
        print("Clicking submit button...")
        await page.click('button[type="submit"]')
        await asyncio.sleep(4)

        status = await page.evaluate("""async () => {
            const res = await fetch('/api/user-status', { headers: { 'X-API-Key': 'xb3MdwdLrZrpaDXvrLLwfP==' } });
            return await res.json();
        }""")
        print("User status after login:", status)

        cookies = await context.cookies()
        dracinema_cookies = {c['name']: c['value'] for c in cookies if 'dracinema' in c['domain']}
        print("Cookies captured:", list(dracinema_cookies.keys()))

        with open("D:/temp_scraper/dracinema_vip_cookies.json", "w", encoding="utf-8") as f:
            json.dump(dracinema_cookies, f, indent=2)
        print("Saved cookies successfully!")

    await browser.close()
    await p.stop()

asyncio.run(solve_and_login())
