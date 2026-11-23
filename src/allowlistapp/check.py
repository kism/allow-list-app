"""Exit 0 if an IP is in the allowlist database, 1 if not. For fail2ban's ignorecommand.

Reads the csv only, so it's safe to run as root (fail2ban) without changing the file's owner.
"""

import argparse
import ipaddress
import sys
from pathlib import Path

from allowlistapp.services.allowlist import _contains, normalise_ip
from allowlistapp.services.database import Database


def is_allowed(db_path: Path, ip: str) -> bool:
    """Check if ip is inside any row of the database, rows include the default allowed_subnets."""
    try:
        network = ipaddress.ip_network(normalise_ip(ip))
    except ValueError:
        return False

    for row in Database(db_path).get_allowlist():
        try:
            if _contains(normalise_ip(row["ip"]), network):
                return True
        except ValueError:
            continue  # The csv can be edited by hand, skip bad rows like the app does
    return False


def main() -> None:
    """Main entrypoint."""
    parser = argparse.ArgumentParser(prog="allowlistapp-check", description=__doc__)
    parser.add_argument("--db", type=Path, required=True, help="Path to the allowlist database.csv")
    parser.add_argument("ip", help="IP address to check")
    args = parser.parse_args()
    sys.exit(0 if is_allowed(args.db, args.ip) else 1)


if __name__ == "__main__":
    main()  # pragma: no cover
