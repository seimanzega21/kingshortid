import asyncio
import json
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

async def auto_click():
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

    # Set email and password via evaluate to avoid unwanted page scrolling
    await page.evaluate("""() => {
        function setVal(input, val) {
            input.value = val;
            input.dispatchEvent(new Event('input', { bubbles: true }));
            input.dispatchEvent(new Event('change', { bubbles: true }));
        }
        const e = document.querySelector('input[type="email"]');
        const p = document.querySelector('input[type="password"]');
        setVal(e, 'manjhega@gmail.com');
        setVal(p, 'seiman21');
    }""")

    rect = await page.evaluate("""() => {
        const input = document.querySelector('input[name="cf-turnstile-response"]');
        const container = input ? (input.parentElement || input) : null;
        if (!container) return null;
        const r = container.getBoundingClientRect();
        return { x: r.x, y: r.y, width: r.width, height: r.height };
    }""")
    print("Container rect:", rect)

    click_x = rect['x'] + 28
    click_y = rect['y'] + rect['height'] / 2
    print(f"Clicking Turnstile checkbox at ({click_x}, {click_y})...")

    await page.mouse.move(click_x, click_y)
    await asyncio.sleep(0.3)
    await page.mouse.click(click_x, click_y)
    print("Clicked!")

    await page.screenshot(path="D:/temp_scraper/just_clicked.png")

    token = None
    for i in range(20):
        val = await page.evaluate("() => document.querySelector('input[name=\"cf-turnstile-response\"]')?.value")
        disabled = await page.evaluate("() => document.querySelector('button[type=\"submit\"]')?.disabled")
        print(f"[{i}s] Token: {len(val) if val else 0}, Submit disabled: {disabled}")
        if val and not disabled:
            token = val
            break
        await asyncio.sleep(1)

    await page.screenshot(path="D:/temp_scraper/after_waiting.png")

    if token:
        print("TURNSTILE SUCCESS! Submitting form...")
        await page.click('button[type="submit"]')
        await asyncio.sleep(4)

        status = await page.evaluate("""async () => {
            const res = await fetch('/api/user-status', { headers: { 'X-API-Key': 'xb3MdwdLrZrpaDXvrLLwfP==' } });
            return await res.json();
        }""")
        print("Status after submit:", status)

        cookies = await context.cookies()
        dracinema_cookies = {c['name']: c['value'] for c in cookies if 'dracinema' in c['domain']}
        with open("D:/temp_scraper/dracinema_vip_cookies.json", "w", encoding="utf-8") as f:
            json.dump(dracinema_cookies, f, indent=2)
        print("Saved cookies to dracinema_vip_cookies.json!")

    await browser.close()
    await p.stop()

asyncio.run(auto_click())
