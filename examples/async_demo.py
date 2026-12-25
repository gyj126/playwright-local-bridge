"""Use the async API to list accessible tabs in the Default Chrome profile."""

import asyncio

from playwright.async_api import async_playwright


async def main() -> None:
    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp(
            "extension://chrome?bridge=local", timeout=120_000
        )
        try:
            context = browser.contexts[0]
            print(f"Connected to {len(context.pages)} tabs")
            for page in context.pages:
                print(await page.title())
        finally:
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
