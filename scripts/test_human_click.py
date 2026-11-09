import asyncio
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

async def test_human_click():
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
    target_x = rect['x'] + 27
    target_y = rect['y'] + rect['height'] / 2

    # Move mouse with multiple steps from random position
    print(f"Moving mouse naturally from (100, 100) to ({target_x}, {target_y})...")
    await page.mouse.move(100, 100)
    await asyncio.sleep(0.2)
    await page.mouse.move(target_x, target_y, steps=25)
    await asyncio.sleep(0.4)

    # Click with human duration
    print("Pressing mouse down...")
    await page.mouse.down()
    await asyncio.sleep(0.16)
    print("Releasing mouse up...")
    await page.mouse.up()
    await asyncio.sleep(1)

    for i in range(15):
        val = await page.evaluate("() => document.querySelector('input[name=\"cf-turnstile-response\"]')?.value")
        print(f"[{i}s] Token: {len(val) if val else 0}")
        if val:
            print("SUCCESS! Token:", val[:40])
            break
        await asyncio.sleep(1)

    await page.screenshot(path="D:/temp_scraper/human_click_result.png")
    await browser.close()
    await p.stop()

asyncio.run(test_human_click())
