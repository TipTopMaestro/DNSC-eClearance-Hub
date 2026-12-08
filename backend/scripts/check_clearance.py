import argparse
import json

from app.services.clearance_service import (
    get_clearance_summary
)

from app.utils.validators import (
    validate_student_id
)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("student_id")
    parser.add_argument("period_id", type=int)

    args = parser.parse_args()

    if not validate_student_id(args.student_id):
        parser.error("Invalid student ID.")

    if args.period_id <= 0:
        parser.error("Invalid period ID.")

    try:
        summary = get_clearance_summary(
            args.student_id,
            args.period_id
        )

    except ValueError as error:
        parser.exit(1, f"{error}\n")

    print(json.dumps(summary, indent=4))


if __name__ == "__main__":
    main()
