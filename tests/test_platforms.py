"""The platform tests never start Chrome or touch a real credentials store."""

import hashlib
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from playwright.local_bridge import platforms as api

URL = f"chrome-extension://{api.EXTENSION_ID}/connect.html?profile=Profile%201#nonce"


@pytest.mark.parametrize("profile", ["", ".", "..", "../Default", r"C:\dir", "dir/", "p\0", " p", "p."])
def test_profile_directory_name_only(profile):
    with pytest.raises(ValueError, match="Profile"):
        api.validate_profile(profile)


def test_windows_device_names_and_batch_scripts_are_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "platform", "win32")
    with pytest.raises(ValueError):
        api.validate_profile("NUL.txt")
    batch = tmp_path / "fake.cmd"
    batch.touch()
    with pytest.raises(FileNotFoundError):
        api._chrome(str(batch))


@pytest.mark.parametrize("system", ["darwin", "win32"])
def test_account_separates_profiles_and_data_directories(system, tmp_path, monkeypatch):
    monkeypatch.setattr(api, "platform", system)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    root = tmp_path / ("Library/Application Support/Google/Chrome" if system == "darwin"
                       else "Google/Chrome/User Data")
    default = api.account("Profile 1", None)
    assert default == api.account("Profile 1", str(root))
    assert default != api.account("Default", str(root))
    assert default != api.account("Profile 1", str(tmp_path))
    assert str(tmp_path) not in default


@pytest.mark.parametrize("system", ["darwin", "win32"])
def test_background_launch(system, tmp_path, monkeypatch):
    monkeypatch.setattr(api, "platform", system)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.delenv("PROGRAMFILES", raising=False)
    monkeypatch.delenv("PROGRAMFILES(X86)", raising=False)
    executable = (Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
                  if system == "darwin" else tmp_path / "Google/Chrome/Application/chrome.exe")
    monkeypatch.setattr(Path, "is_file", lambda path: path == executable)
    spawn, thread = Mock(), Mock()
    monkeypatch.setattr(subprocess, "Popen", spawn)
    monkeypatch.setattr(api, "Thread", thread)
    data = tmp_path / "test & spaces"
    api.launch(URL, "Profile 1", True, user_data_dir=str(data))
    assert spawn.call_args.args == ([
        str(executable), "--profile-directory=Profile 1", f"--user-data-dir={data.resolve()}",
        "--open-in-background", URL,
    ],)
    assert spawn.call_args.kwargs["shell"] is False
    assert spawn.call_args.kwargs["start_new_session"] is (system == "darwin")
    thread.assert_called_once_with(target=spawn.return_value.wait, daemon=True)
    thread.return_value.start.assert_called_once_with()


def test_explicit_executable_and_foreground_pairing(tmp_path, monkeypatch):
    spawn = Mock()
    monkeypatch.setattr(subprocess, "Popen", spawn)
    monkeypatch.setattr(api, "Thread", Mock())
    executable = tmp_path / "Chrome test.exe"
    executable.touch()
    api.launch(URL, "Default", False, executable_path=str(executable))
    assert spawn.call_args.args == ([str(executable.resolve()), "--profile-directory=Default", URL],)
    with pytest.raises(FileNotFoundError):
        api.launch(URL, "Default", False, executable_path=str(tmp_path / "absent.exe"))
    with pytest.raises(ValueError):
        api.launch("https://example.com", "Default", False, executable_path=str(executable))
    spawn.assert_called_once()


@pytest.mark.parametrize("system,module,cls", [
    ("win32", "keyring.backends.Windows", "WinVaultKeyring"),
    ("darwin", "keyring.backends.macOS", "Keyring"),
])
def test_native_store_only(system, module, cls, monkeypatch):
    monkeypatch.setattr(api, "platform", system)
    store = Mock()
    monkeypatch.setitem(sys.modules, module, SimpleNamespace(**{cls: lambda: store}))
    store.get_password.return_value = None
    assert api.load_key("account") is None
    api.forget_key("account")
    store.delete_password.assert_not_called()
    api.save_key("account", "example")
    store.set_password.assert_called_once_with("account", "Chrome", "example")
    if system == "win32":
        assert store.persist == "local machine"
    store.get_password.return_value = "example"
    assert api.load_key("account") == "example"
    api.forget_key("account")
    store.delete_password.assert_called_once_with("account", "Chrome")
    store.get_password.side_effect = OSError("private detail")
    with pytest.raises(RuntimeError, match="credential store") as error:
        api.load_key("account")
    assert "private detail" not in str(error.value)


def test_store_id_gets_its_own_pairing_without_losing_legacy_keys(tmp_path, monkeypatch):
    profile = "Default"
    path = os.path.normcase(tmp_path.resolve() / profile)
    legacy = "Playwright Local Bridge/" + hashlib.sha256(os.fsencode(path)).hexdigest()
    monkeypatch.setattr(api, "EXTENSION_ID", "bdoodafiliebmbglndmpcbikejndihkh")
    assert api.account(profile, str(tmp_path)) == legacy
    monkeypatch.setattr(api, "EXTENSION_ID", "a" * 32)
    store = api.account(profile, str(tmp_path))
    assert store != legacy
    assert store == api.account(profile, str(tmp_path))
    monkeypatch.setattr(api, "EXTENSION_ID", "b" * 32)
    assert api.account(profile, str(tmp_path)) not in (legacy, store)
