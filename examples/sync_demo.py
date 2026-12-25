"""Print the titles of accessible tabs in the Default Chrome profile."""

from playwright.sync_api import sync_playwright


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(
            "extension://chrome?bridge=local", timeout=120_000
        )
        try:
            context = browser.contexts[0]
            print(f"Connected to {len(context.pages)} tabs")
            for page in context.pages:
                print(page.title())
        finally:
            browser.close()


if __name__ == "__main__":
    main()
