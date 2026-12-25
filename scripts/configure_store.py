"""Bind a Chrome Web Store dashboard Item ID to its public key, or verify the binding."""
import argparse
import base64
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "extension/manifest.json"
PLATFORMS = ROOT / "python/playwright/local_bridge/platforms.py"
# Written only after comparing the two values copied from the developer dashboard.
STORE_ITEM = ROOT / "scripts/store-item-id.txt"
ID_LINE = re.compile(r'^EXTENSION_ID = "([a-p]{32})"$', re.MULTILINE)


def extension_id(key: str) -> str:
    """Chrome maps the first 128 bits of SHA-256 of the DER public key to a–p."""
    der = base64.b64decode(key, validate=True)
    # SubjectPublicKeyInfo starts with two sequences. Reject raw private keys,
    # whose outer sequence starts with an integer version instead.
    if len(der) < 32 or der[0] != 0x30 or der[1] > 0x84:
        raise ValueError("Expected a Chrome Web Store public key")
    offset = 2 if der[1] < 0x80 else 2 + (der[1] & 0x7F)
    if der[offset] != 0x30:
        raise ValueError("Expected a public key in SubjectPublicKeyInfo format")
    prefix = hashlib.sha256(der).hexdigest()[:32]
    return prefix.translate(str.maketrans("0123456789abcdef", "abcdefghijklmnop"))


def verify_identity(manifest: dict, *, require_store: bool = False) -> str:
    item = extension_id(manifest["key"])
    if ID_LINE.findall(PLATFORMS.read_text(encoding="utf-8")) != [item]:
        raise ValueError("Extension ID differs from the Python client")
    if STORE_ITEM.exists():
        if STORE_ITEM.read_text(encoding="ascii").strip() != item:
            raise ValueError("Extension ID differs from the verified store item")
    elif require_store:
        raise ValueError("Cannot publish before binding the Chrome Web Store item with configure_store.py")
    return item


def configure(item: str, public_key: Path) -> None:
    pem = public_key.read_text(encoding="ascii").strip()
    if "PRIVATE" in pem:
        raise ValueError("Never supply a private key. Use Package > View public key")
    key = "".join(pem.removeprefix("-----BEGIN PUBLIC KEY-----").removesuffix("-----END PUBLIC KEY-----").split())
    if extension_id(key) != item:
        raise ValueError("Public key and dashboard Item ID do not match")
    if STORE_ITEM.exists() and STORE_ITEM.read_text(encoding="ascii").strip() != item:
        raise ValueError("This project is already bound to a different Chrome Web Store item")

    manifest = json.loads(MANIFEST.read_bytes())
    manifest["key"] = key
    platforms, count = ID_LINE.subn(f'EXTENSION_ID = "{item}"', PLATFORMS.read_text(encoding="utf-8"))
    if count != 1:
        raise ValueError("Could not identify exactly one Python EXTENSION_ID")
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    PLATFORMS.write_text(platforms, encoding="utf-8")
    STORE_ITEM.write_text(item + "\n", encoding="ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify a previously bound store item without editing files")
    parser.add_argument("--item-id", help="The 32-letter Item ID shown in the Chrome Web Store developer dashboard")
    parser.add_argument("--public-key", type=Path, help="File containing View public key output (PEM or raw Base64)")
    args = parser.parse_args()
    if args.check:
        if args.item_id or args.public_key:
            parser.error("--check accepts no other arguments")
    else:
        if not args.public_key or not re.fullmatch("[a-p]{32}", args.item_id or ""):
            parser.error("Specify --item-id and --public-key, or use --check")
        configure(args.item_id, args.public_key)
    print("Verified Chrome Web Store ID:", verify_identity(json.loads(MANIFEST.read_bytes()), require_store=True))
