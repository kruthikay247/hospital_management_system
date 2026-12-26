from operations import (
    get_all_tables,
    insert_patient,
    display_patients,
    search_patient,
    update_patient,
    delete_patient
)


def main():

    while True:

        print("\n================================")
        print("    PATIENT MANAGEMENT SYSTEM")
        print("================================")

        print("1. Display Database Tables")
        print("2. Add New Patient")
        print("3. Display All Patients")
        print("4. Search Patient")
        print("5. Update Patient Details")
        print("6. Delete Patient")
        print("7. Exit")

        choice = input("\nEnter Your Choice: ")

        if choice == "1":
            get_all_tables()

        elif choice == "2":
            insert_patient()

        elif choice == "3":
            display_patients()

        elif choice == "4":
            search_patient()

        elif choice == "5":
            update_patient()

        elif choice == "6":
            delete_patient()

        elif choice == "7":
            print("Thank you for using Patient Management System!")
            break

        else:
            print("Invalid choice! Please try again.")


if __name__ == "__main__":
    main()