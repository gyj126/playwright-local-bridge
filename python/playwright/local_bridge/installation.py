"""Check distribution ownership without opening a browser or the credential store."""
from importlib import metadata
from pathlib import Path

DISTRIBUTION = "playwright-local-bridge"
REPAIR = (
    "Remove the playwright dependency from this project and install playwright-local-bridge "
    "in a fresh virtual environment. Use separate environments if you need both packages."
)


def check_conflict() -> None:
    """Both distributions write the same module files and console script."""
    try:
        other = metadata.version("playwright")
        bridge = metadata.version(DISTRIBUTION)
    except metadata.PackageNotFoundError:
        return
    raise RuntimeError(
        f"Conflicting installations of playwright {other} and {DISTRIBUTION} {bridge}. {REPAIR}"
    )


def doctor() -> str:
    """Compare the imported code with this interpreter's installed distribution."""
    check_conflict()
    try:
        dist = metadata.distribution(DISTRIBUTION)
        from playwright._repo_version import version
    except (metadata.PackageNotFoundError, ImportError):
        raise RuntimeError(f"Missing {DISTRIBUTION} metadata or version module. {REPAIR}") from None
    installed = Path(dist.locate_file("playwright/local_bridge/installation.py"))
    if Path(__file__).resolve() != installed.resolve() or dist.version != version:
        raise RuntimeError(
            f"Imported playwright ({version}) does not match {DISTRIBUTION} ({dist.version}). {REPAIR}"
        )
    return f"OK: {DISTRIBUTION} {version} provides playwright in this environment."
