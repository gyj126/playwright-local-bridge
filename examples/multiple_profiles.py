"""Connect to explicitly named Chrome profiles one at a time.

Usage: python examples/multiple_profiles.py Default "Profile 1"
"""

import argparse
from urllib.parse import quote

from playwright.sync_api import sync_playwright


def main() -> None:
    parser = argparse.ArgumentParser(description="Count tabs in each Chrome profile.")
    parser.add_argument(
        "profiles", nargs="+", help="Profile directory name shown at chrome://version/"
    )
    args = parser.parse_args()
    with sync_playwright() as p:
        for profile in args.profiles:
            endpoint = f"extension://chrome/{quote(profile, safe='')}?bridge=local"
            print(f"Connecting to {profile}", flush=True)
            browser = p.chromium.connect_over_cdp(endpoint, timeout=120_000)
            try:
                print(f"{profile} has {len(browser.contexts[0].pages)} accessible tabs")
            finally:
                browser.close()


if __name__ == "__main__":
    main()
