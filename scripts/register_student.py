from registration.manager import RegistrationManager


def main():
    print()
    print("=" * 40)
    print("       AI ATTENDANCE SYSTEM")
    print("        STUDENT REGISTRATION")
    print("=" * 40)
    print()

    roll_no = input("Roll number: ").strip()
    name = input("Name: ").strip()
    department = input("Department: ").strip()
    year = input("Year: ").strip()

    print()
    print("Starting face registration...")
    print("Please look at the camera when it opens.")
    print()

    manager = RegistrationManager()

    success, message = manager.register(
        roll_no=roll_no,
        name=name,
        department=department,
        year=year,
    )

    print()

    if success:
        print("=" * 40)
        print("      REGISTRATION SUCCESSFUL")
        print("=" * 40)
        print(f"Name       : {name}")
        print(f"Roll Number: {roll_no}")
        print(f"Department : {department}")
        print(f"Year       : {year}")
        print()
        print("Student and face embedding saved to PostgreSQL.")
    else:
        print("=" * 40)
        print("       REGISTRATION FAILED")
        print("=" * 40)
        print(message)


if __name__ == "__main__":
    main()