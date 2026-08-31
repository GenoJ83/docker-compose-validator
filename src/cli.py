import argparse
import sys
from src import __version__

def build_parser():
    parser = argparse.ArgumentParser(description="Static docker-compose security linter, port collision detector & volume validator")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--input", "-i", type=str, help="Path to input target")
    parser.add_argument("--json", action="store_true", help="Output results in JSON format")
    return parser

def main():
    parser = build_parser()
    args = parser.parse_args()
    print(f"[docker-compose-validator] v{__version__} ready.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
