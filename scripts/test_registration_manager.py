from registration.manager import RegistrationManager

def main():
    manager = RegistrationManager(
        camera_source = 0,
        samples_required = 10,
        sample_interval = 0.5
    )
    
    success, message = manager.register(
        roll_no = "Test_MANAGER_001",
        name="Test Manager Student",
        department = "ENTC",
        year="Btech"
    )
    
    print()
    print("Result:", message)

    if success:
        print("Registration completed successfully.")

    else:
        print("Registration failed.")

if __name__ == "__main__":
    main()
    