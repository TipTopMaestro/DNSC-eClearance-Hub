
from getpass import getpass

from app.database import (
    init_db,
    init_additional_tables
)

from app.repositories.users import (
    create_user,
    find_user_by_username
)

from app.repositories.students import find_student


DEMO_STUDENT_ID = "2026-29417"


def main():
    init_db()
    init_additional_tables()

    accounts = [
        {
            "username": "admin01",
            "role": "ADMIN"
        },
        {
            "username": "registrar01",
            "role": "STAFF",
            "office": "REGISTRAR"
        },
        {
            "username": "library01",
            "role": "STAFF",
            "office": "LIBRARY"
        },
        {
            "username": "accounting01",
            "role": "STAFF",
            "office": "ACCOUNTING"
        },
        {
            "username": "affairs01",
            "role": "STAFF",
            "office": "STUDENT_AFFAIRS"
        }
    ]

    # The student account can only be created
    # after the official Registrar sync.
    if find_student(DEMO_STUDENT_ID) is not None:
        accounts.append({
            "username": "student01",
            "role": "STUDENT",
            "student_id": DEMO_STUDENT_ID
        })

    else:
        print(
            "Student account deferred. "
            "Synchronize the Registrar masterlist "
            "and run this script again."
        )

    for account in accounts:
        username = account["username"]

        existing = find_user_by_username(username)

        if existing:
            if (
                existing["role"] != account["role"]
                or existing["student_id"]
                    != account.get("student_id")
                or existing["office"]
                    != account.get("office")
            ):
                print(
                    f"{username} already exists "
                    "with different account details. "
                    "Review manually."
                )
                continue

            print(f"{username} already exists.")
            continue

        password = getpass(
            f"Password for {username}: "
        )

        confirm = getpass(
            "Confirm password: "
        )

        if password != confirm:
            print("Passwords do not match.")
            continue

        try:
            create_user(
                password=password,
                **account
            )

            print(
                f"{username} created successfully."
            )

        except ValueError as error:
            print(error)

    print("User setup finished.")


if __name__ == "__main__":
    main()
