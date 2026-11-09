import asyncio
from playwright.async_api import async_playwright

async def inspect():
    p = await async_playwright().start()
    browser = await p.chromium.launch(
        headless=True,
        args=['--no-sandbox', '--disable-blink-features=AutomationControlled']
    )
    context = await browser.new_context()
    page = await context.new_page()
    await page.goto('https://www.dracinema.com/profile?auth=login', timeout=20000)
    await asyncio.sleep(4)

    frames = page.frames
    print(f"Total frames: {len(frames)}")
    for f in frames:
        print("Frame URL:", f.url)
        if "challenge-platform" in f.url:
            content = await f.content()
            print("Challenge frame length:", len(content))
            checkbox = await f.query_selector('input[type="checkbox"], #challenge-stage')
            print("Checkbox found:", bool(checkbox))

    await browser.close()
    await p.stop()

asyncio.run(inspect())
