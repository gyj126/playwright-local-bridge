"""Remove this account's cached key without starting Chrome."""
import argparse

from . import platforms


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["forget"])
    parser.add_argument("--profile", default="Default")
    parser.add_argument("--user-data-dir")
    args = parser.parse_args()
    try:
        platforms.forget_key(platforms.account(args.profile, args.user_data_dir))
    except (ValueError, RuntimeError) as exc:
        parser.error(str(exc))
    print("Local key removed. Revoke access in the extension to invalidate any other copies.")


if __name__ == "__main__":
    main()
