from database import get_connection


# 1. Display all table names
def get_all_tables():
    conn = get_connection()

    if conn:
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT table_name FROM user_tables")
            records = cursor.fetchall()

            print("\n--- DATABASE TABLES ---")
            for record in records:
                print(record[0])

        except Exception as e:
            print("Error:", e)

        finally:
            cursor.close()
            conn.close()


# 2. Insert patient details
def insert_patient():
    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            patient_id = int(input("Enter Patient ID: "))
            patient_name = input("Enter Patient Name: ")
            age = int(input("Enter Age: "))
            gender = input("Enter Gender: ")
            phone = input("Enter Phone Number: ")

            if age <= 0:
                print("Age must be greater than zero!")
                return

            query = """
            INSERT INTO PATIENT
            (PATIENT_ID, PATIENT_NAME, AGE, GENDER, PHONE)
            VALUES (:1, :2, :3, :4, :5)
            """

            cursor.execute(query, (
                patient_id, patient_name, age, gender, phone
            ))

            conn.commit()
            print("Patient inserted successfully!")

        except Exception as e:
            conn.rollback()
            print("Error inserting patient:", e)

        finally:
            cursor.close()
            conn.close()


# 3. Display all patient details
def display_patients():
    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            cursor.execute("SELECT * FROM PATIENT")
            records = cursor.fetchall()

            print("\n--- PATIENT DETAILS ---")

            if not records:
                print("No patient records found!")
            else:
                for record in records:
                    print(record)

        except Exception as e:
            print("Error:", e)

        finally:
            cursor.close()
            conn.close()


# 4. Search patient by ID
def search_patient():
    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            patient_id = int(input("Enter Patient ID: "))

            query = """
            SELECT * FROM PATIENT
            WHERE PATIENT_ID = :1
            """

            cursor.execute(query, (patient_id,))
            record = cursor.fetchone()

            if record:
                print("\nPatient Found!")
                print(record)
            else:
                print("Patient not found!")

        except Exception as e:
            print("Error:", e)

        finally:
            cursor.close()
            conn.close()


# 5. Update patient details
def update_patient():
    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            patient_id = int(input("Enter Patient ID to update: "))

            cursor.execute(
                "SELECT * FROM PATIENT WHERE PATIENT_ID = :1",
                (patient_id,)
            )

            if not cursor.fetchone():
                print("Patient not found!")
                return

            name = input("Enter New Name: ")
            age = int(input("Enter New Age: "))
            gender = input("Enter New Gender: ")
            phone = input("Enter New Phone Number: ")

            if age <= 0:
                print("Age must be greater than zero!")
                return

            query = """
            UPDATE PATIENT
            SET PATIENT_NAME = :1,
                AGE = :2,
                GENDER = :3,
                PHONE = :4
            WHERE PATIENT_ID = :5
            """

            cursor.execute(
                query,
                (name, age, gender, phone, patient_id)
            )

            conn.commit()
            print("Patient details updated successfully!")

        except Exception as e:
            conn.rollback()
            print("Error updating patient:", e)

        finally:
            cursor.close()
            conn.close()


# 6. Delete patient details
def delete_patient():
    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            patient_id = int(input("Enter Patient ID to delete: "))

            cursor.execute(
                "SELECT * FROM PATIENT WHERE PATIENT_ID = :1",
                (patient_id,)
            )

            if not cursor.fetchone():
                print("Patient not found!")
                return

            confirm = input(
                "Are you sure you want to delete? (yes/no): "
            )

            if confirm.lower() == "yes":

                cursor.execute(
                    "DELETE FROM PATIENT WHERE PATIENT_ID = :1",
                    (patient_id,)
                )

                conn.commit()
                print("Patient deleted successfully!")

            else:
                print("Deletion cancelled.")

        except Exception as e:
            conn.rollback()
            print("Error deleting patient:", e)

        finally:
            cursor.close()
            conn.close()