"""Reset one synthetic S09 run without touching other run data."""
import argparse

from s09.contracts import RUN_ID, validate_run_id
from s09.repository import S09Repository


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", default=RUN_ID)
    args = parser.parse_args()

    run_id = validate_run_id(args.run_id)
    S09Repository().reset_run(run_id)
    print(f"Reset completed for synthetic run {run_id}")


if __name__ == "__main__":
    main()
