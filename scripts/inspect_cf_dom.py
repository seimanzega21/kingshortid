import asyncio
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

async def inspect_dom():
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

    # Search for "Verify you are human"
    elem = await page.get_by_text("Verify you are human").element_handle()
    if elem:
        print("Found text element directly in main page!")
        box = await elem.bounding_box()
        print("Bounding box:", box)
    else:
        print("Not in main page, searching across all frames...")
        for i, f in enumerate(page.frames):
            content = await f.content()
            if "Verify you are human" in content:
                print(f"Found in frame {i} (URL: {f.url})!")
                # Find checkbox in that frame
                cb = await f.query_selector('input[type="checkbox"], .cb-c, [type="checkbox"], span')
                print("Element in frame:", bool(cb))

    await browser.close()
    await p.stop()

asyncio.run(inspect_dom())
