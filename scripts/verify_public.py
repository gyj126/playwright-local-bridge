"""Compare the public PyPI and GitHub release with this workflow's tested artifacts."""
import hashlib
import json
import time
from urllib.request import urlopen

from build_wheels import NAME, PLATFORMS, PROJECT, ROOT, VERSION, wheel_filename

DIST = ROOT / "dist"


def fetch(url):
    with urlopen(url, timeout=30) as response:
        return response.read()


def verify():
    url = f"https://pypi.org/pypi/{NAME}/{VERSION}/json"
    package = json.loads(fetch(url))
    if package["info"]["name"] != NAME or package["info"]["version"] != VERSION:
        raise ValueError("Unexpected name or version from PyPI")
    files = package["urls"]
    expected = {wheel_filename(platform) for platform in PLATFORMS}
    if len(files) != len(expected) or {item["filename"] for item in files} != expected:
        raise ValueError("Unexpected list of wheels on PyPI")
    for item in files:
        wheel = DIST / item["filename"]
        if (item["yanked"] or item["size"] != wheel.stat().st_size
                or hashlib.sha256(wheel.read_bytes()).hexdigest() != item["digests"]["sha256"]):
            raise ValueError(f"Wheel differs from tested artifact: {wheel.name}")
        print(wheel.name, item["digests"]["sha256"])
    for asset in ("playwright-local-bridge-extension.zip", "SHA256SUMS.txt"):
        if fetch(f"{PROJECT}/releases/latest/download/{asset}") != (DIST / asset).read_bytes():
            raise ValueError(f"Latest asset differs from tested artifact: {asset}")
        print("Verified", asset)


if __name__ == "__main__":
    for attempt in range(12):
        try:
            verify()
            break
        except (OSError, ValueError) as error:
            if attempt == 11:
                raise
            print(f"Public release not yet verified ({error}). Retrying in 10s.", flush=True)
            time.sleep(10)
