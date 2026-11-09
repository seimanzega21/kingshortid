import asyncio
import os
from playwright.async_api import async_playwright

chrome_path = r'C:\Program Files\Google\Chrome\Application\chrome.exe'

async def test():
    print('Starting playwright...')
    p = await async_playwright().start()
    print('Launching chrome...')
    browser = await p.chromium.launch(
        executable_path=chrome_path,
        headless=True,
        args=['--no-sandbox', '--disable-setuid-sandbox', '--disable-blink-features=AutomationControlled']
    )
    print('Creating context...')
    context = await browser.new_context()
    page = await context.new_page()
    print('Goto page...')
    await page.goto('https://www.dracinema.com/profile?auth=login', timeout=20000)
    print('Title:', await page.title())
    await asyncio.sleep(5)
    val = await page.evaluate('() => document.querySelector("input[name=\'cf-turnstile-response\']")?.value')
    print('Token len:', len(val) if val else 0)
    await browser.close()
    await p.stop()

asyncio.run(test())
