import asyncio
import json
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

async def test_stealth():
    p = await async_playwright().start()
    browser = await p.chromium.launch(
        headless=True,
        args=[
            '--disable-blink-features=AutomationControlled',
            '--no-sandbox',
            '--disable-setuid-sandbox'
        ]
    )
    context = await browser.new_context(
        viewport={'width': 1280, 'height': 800},
        user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36'
    )
    page = await context.new_page()
    await Stealth().apply_stealth_async(page)

    print("Navigating to login...")
    await page.goto("https://www.dracinema.com/profile?auth=login", timeout=25000)
    await page.wait_for_selector('input[type="email"]', timeout=15000)

    print("Filling credentials...")
    await page.fill('input[type="email"]', 'manjhega@gmail.com')
    await page.fill('input[type="password"]', 'seiman21')

    print("Waiting for Turnstile...")
    token = None
    for i in range(25):
        val = await page.evaluate("() => document.querySelector('input[name=\"cf-turnstile-response\"]')?.value")
        disabled = await page.evaluate("() => document.querySelector('button[type=\"submit\"]')?.disabled")
        print(f"[{i}s] Turnstile: {len(val) if val else 0}, Submit disabled: {disabled}")
        if val and not disabled:
            token = val
            print("TURNSTILE PASSED!")
            break
        await asyncio.sleep(1)

    if token:
        print("Clicking submit...")
        await page.click('button[type="submit"]')
        await asyncio.sleep(4)

        status = await page.evaluate("""async () => {
            const res = await fetch('/api/user-status', { headers: { 'X-API-Key': 'xb3MdwdLrZrpaDXvrLLwfP==' } });
            return await res.json();
        }""")
        print("User status after login:", status)

        cookies = await context.cookies()
        dracinema_cookies = {c['name']: c['value'] for c in cookies if 'dracinema' in c['domain']}
        with open("D:/temp_scraper/playwright_cookies.json", "w", encoding="utf-8") as f:
            json.dump(dracinema_cookies, f, indent=2)
        print("Saved playwright_cookies.json successfully!")

    await browser.close()
    await p.stop()

asyncio.run(test_stealth())
