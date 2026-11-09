import asyncio
import json
from playwright.async_api import async_playwright

async def login_dracinema():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        )
        page = await context.new_page()
        print("Navigating to login page...")
        await page.goto("https://www.dracinema.com/profile?auth=login", wait_until="domcontentloaded")
        await page.wait_for_selector('input[type="email"]', timeout=15000)

        print("Filling credentials...")
        await page.fill('input[type="email"]', 'manjhega@gmail.com')
        await page.fill('input[type="password"]', 'seiman21')

        # Check turnstile response input
        for _ in range(20):
            val = await page.evaluate("() => document.querySelector('input[name=\"cf-turnstile-response\"]')?.value")
            disabled = await page.evaluate("() => document.querySelector('button[type=\"submit\"]')?.disabled")
            print(f"Turnstile token length: {len(val) if val else 0}, Submit disabled: {disabled}")
            if val and not disabled:
                break
            await asyncio.sleep(1)

        print("Clicking submit...")
        await page.click('button[type="submit"]')
        await asyncio.sleep(4)

        # Check cookies and user status
        cookies = await context.cookies()
        print(f"Captured {len(cookies)} cookies:")
        for c in cookies:
            if 'dracinema' in c['domain']:
                print(f"  {c['name']} = {c['value'][:30]}...")

        status = await page.evaluate("""async () => {
            const res = await fetch('/api/user-status', { headers: { 'X-API-Key': 'xb3MdwdLrZrpaDXvrLLwfP==' } });
            return await res.json();
        }""")
        print("User status:", status)

        # Save cookies if logged in
        dracinema_cookies = {c['name']: c['value'] for c in cookies if 'dracinema' in c['domain']}
        with open("D:/temp_scraper/playwright_cookies.json", "w", encoding="utf-8") as f:
            json.dump(dracinema_cookies, f, indent=2)

        await browser.close()

asyncio.run(login_dracinema())
