"""Check the installation or remove a cached pairing key without starting Chrome."""
import argparse

from . import platforms
from .installation import doctor


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("doctor", help="Check package ownership and version consistency.")
    forget = commands.add_parser("forget", help="Remove the stored key for a Chrome profile.")
    forget.add_argument("--profile", default="Default")
    forget.add_argument("--user-data-dir")
    args = parser.parse_args()
    if args.action == "doctor":
        try:
            print(doctor())
        except RuntimeError as exc:
            parser.exit(1, f"{exc}\n")
        return
    try:
        platforms.forget_key(platforms.account(args.profile, args.user_data_dir))
    except (ValueError, RuntimeError) as exc:
        parser.error(str(exc))
    print("Local key removed. Revoke access in the extension to invalidate any other copies.")


if __name__ == "__main__":
    main()
