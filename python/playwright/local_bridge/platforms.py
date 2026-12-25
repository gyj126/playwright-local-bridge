"""Launch Chrome in the chosen profile and store pairing keys in the OS vault."""

from __future__ import annotations

import hashlib
import os
import re
import subprocess
from contextlib import contextmanager
from pathlib import Path
from sys import platform
from threading import Thread

EXTENSION_ID = "lhpekfnkpphfcggdddbmnchhhfongchc"


def validate_profile(profile: str) -> str:
    if (
        not isinstance(profile, str)
        or not profile
        or profile != profile.strip()
        or profile.endswith(".")
        or re.search(r'[<>:"/\\|?*\x00-\x1f\x7f]', profile)
        or (platform == "win32" and re.match(r"(?i)^(con|nul|prn|aux|com[1-9]|lpt[1-9])(\.|$)", profile))
    ):
        raise ValueError("Specify a Profile folder name such as Default or Profile 1.")
    return profile


def _chrome(executable_path: str | None) -> Path:
    if executable_path:
        paths = [Path(executable_path).expanduser().resolve()]
    elif platform == "darwin":
        paths = [root / "Google Chrome.app/Contents/MacOS/Google Chrome"
                 for root in (Path("/Applications"), Path.home() / "Applications")]
    elif platform == "win32":
        paths = [Path(os.environ[var]) / "Google/Chrome/Application/chrome.exe"
                 for var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA") if os.getenv(var)]
    else:
        raise RuntimeError("Local Bridge supports macOS and Windows.")
    for path in paths:
        if path.is_file() and (platform != "win32" or path.suffix.lower() == ".exe"):
            return path
    raise FileNotFoundError("Chrome not found. Specify executablePath in the connection URL.")


def launch(url: str, profile: str, background: bool, *,
           executable_path: str | None = None, user_data_dir: str | None = None) -> None:
    """Open a temporary extension page. Chrome may outlive this process."""
    if not re.fullmatch(rf"chrome-extension://{EXTENSION_ID}/connect\.html(?:[?#][^\s]*)?", url):
        raise ValueError("Expected a URL for the local extension connection page.")
    args = [str(_chrome(executable_path)), f"--profile-directory={validate_profile(profile)}"]
    if user_data_dir:
        args.append(f"--user-data-dir={Path(user_data_dir).expanduser().resolve()}")
    if background:
        args.append("--open-in-background")
    try:
        proc = subprocess.Popen(
            [*args, url], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, start_new_session=platform == "darwin", shell=False,
        )
    except OSError:
        raise RuntimeError("Unable to launch Chrome. Check its executable path and permissions.") from None
    Thread(target=proc.wait, daemon=True).start()


def account(profile: str, user_data_dir: str | None) -> str:
    """Avoid exposing profile paths in the credential manager's item labels."""
    if user_data_dir:
        root = Path(user_data_dir).expanduser()
    elif platform == "darwin":
        root = Path.home() / "Library/Application Support/Google/Chrome"
    elif platform == "win32" and os.getenv("LOCALAPPDATA"):
        root = Path(os.environ["LOCALAPPDATA"]) / "Google/Chrome/User Data"
    else:
        raise RuntimeError("Unable to locate the Chrome data directory. Specify userDataDir on macOS or Windows.")
    path = os.path.normcase(root.resolve() / validate_profile(profile))
    # An unpacked profile from 1.66.0.1 keeps its existing key. A different
    # extension has different browser storage, so it needs a separate pairing.
    identity = os.fsencode(path)
    if EXTENSION_ID != "bdoodafiliebmbglndmpcbikejndihkh":
        identity = EXTENSION_ID.encode("ascii") + b"\0" + identity
    return "Playwright Local Bridge/" + hashlib.sha256(identity).hexdigest()


@contextmanager
def _vault():
    # Instantiate the OS backend directly. Never fall back to a plaintext keyring.
    try:
        if platform == "darwin":
            from keyring.backends.macOS import Keyring

            vault = Keyring()
        elif platform == "win32":
            from keyring.backends.Windows import WinVaultKeyring

            vault = WinVaultKeyring()
            vault.persist = "local machine"
        else:
            raise RuntimeError
        yield vault
    except Exception:
        raise RuntimeError("Cannot access the system credential store. Check keyring and unlock the account.") from None


def load_key(account: str) -> str | None:
    with _vault() as vault:
        return vault.get_password(account, "Chrome")


def save_key(account: str, key: str) -> None:
    with _vault() as vault:
        vault.set_password(account, "Chrome", key)


def forget_key(account: str) -> None:
    with _vault() as vault:
        if vault.get_password(account, "Chrome") is not None:
            vault.delete_password(account, "Chrome")
