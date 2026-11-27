"""ManeuverGate command line interface."""

import argparse
import sys

from mg_db.repositories import AuditRepository
from mg_db.session import SyncSessionLocal, init_db_sync


def cli() -> None:
    parser = argparse.ArgumentParser(description="ManeuverGate CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # audit subcommand
    audit_parser = subparsers.add_parser("audit", help="Audit log commands")
    audit_sub = audit_parser.add_subparsers(dest="audit_command", required=True)
    
    audit_sub.add_parser("verify", help="Verify cryptographic hash chain integrity")

    args = parser.parse_args()

    if args.command == "audit" and args.audit_command == "verify":
        init_db_sync()
        with SyncSessionLocal() as session:
            result = AuditRepository.verify_chain_sync(session)
            if result.get("valid"):
                print(f"[OK] Audit log chain verified successfully! Total records: {result.get('total_records')}")
                sys.exit(0)
            else:
                print(f"[FAIL] Audit chain verification failed! Broken at ID: {result.get('broken_at_id')}")
                print(f"       Reason: {result.get('reason')}")
                sys.exit(1)


if __name__ == "__main__":
    cli()
