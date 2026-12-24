"""CLI entry point for s4validator."""

import argparse
import json
import sys
import os

from .validator import validate_sie4


def main():
    parser = argparse.ArgumentParser(
        prog="s4validator",
        description="Validate SIE4 (Swedish accounting standard) XML files",
    )
    parser.add_argument(
        "file",
        help="Path to the SIE4 XML file to validate",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="json_output",
        help="Output results as JSON",
    )
    parser.add_argument(
        "--schema",
        choices=["sie4", "sie4-2", "sie4-3", "auto"],
        default="auto",
        help="SIE4 schema version to validate against (default: auto-detect)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Fail on warnings (exit code 2)",
    )

    args = parser.parse_args()

    result = validate_sie4(args.file)

    if args.json_output:
        output = {
            "valid": result.valid,
            "file": result.file_path,
            "sie4_version": result.sie4_version,
            "message_type": result.message_type,
            "errors": [str(e) for e in result.errors],
            "warnings": result.warnings,
        }
        print(json.dumps(output, indent=2, ensure_ascii=False))
    else:
        status = "VALID" if result.valid else "INVALID"
        print(f"SIE4 Validation: {status}")
        print(f"File: {result.file_path}")
        if result.sie4_version:
            print(f"SIE4 Version: {result.sie4_version}")
        if result.message_type:
            print(f"Message Type: {result.message_type}")
        print()

        if result.errors:
            print(f"Errors ({len(result.errors)}):")
            for i, error in enumerate(result.errors, 1):
                print(f"  {i}. {error}")
            print()

        if result.warnings:
            print(f"Warnings ({len(result.warnings)}):")
            for i, warning in enumerate(result.warnings, 1):
                print(f"  {i}. {warning}")
            print()

    # Exit codes:
    # 0 = valid
    # 1 = invalid (errors found)
    # 2 = invalid (warnings only, with --strict)
    if result.valid:
        sys.exit(0)
    elif result.errors:
        sys.exit(1)
    elif args.strict and result.warnings:
        sys.exit(2)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()
