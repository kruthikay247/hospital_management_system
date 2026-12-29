from flask import Flask, render_template, request, jsonify, redirect,session
from flask_cors import CORS
from database import get_connection
from datetime import datetime
from flask import session
from functools import wraps
from werkzeug.security import check_password_hash
import os
from datetime import timedelta
from flask_wtf.csrf import CSRFProtect
from dotenv import load_dotenv

app = Flask(__name__)
csrf = CSRFProtect(app)

app.secret_key = os.environ.get("SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("SECRET_KEY is not configured")

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
    SESSION_REFRESH_EACH_REQUEST=True
)
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):

        if "username" not in session:
            return redirect("/login")

        return f(*args, **kwargs)

    return decorated_function
@app.before_request
def require_login():

    allowed_endpoints = ["login", "static"]

    if request.endpoint in allowed_endpoints:
        return

    if "username" not in session:
        return redirect("/login")
# ==========================================
# LOGIN SYSTEM
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get("username", "")
        password = request.form.get("password", "")

        admin_username = os.environ.get("ADMIN_USERNAME")
        admin_password_hash = os.environ.get("ADMIN_PASSWORD_HASH")

        if (
            admin_username
            and admin_password_hash
            and username == admin_username
            and check_password_hash(admin_password_hash, password)
        ):

            session.clear()
            session["username"] = username
            session.permanent = True

            return redirect("/")

        return render_template(
            "login.html",
            error="Invalid username or password"
        )

    return render_template("login.html")
#===========
# HOME PAGE
# ==========================================

@app.route("/")
def home():

    if "username" not in session:
        return redirect("/login")

    return render_template("index.html")

# ==========================================
# DOCTOR MANAGEMENT
# ==========================================

# ADD DOCTOR
@app.route("/add_doctor", methods=["POST"])
def add_doctor():
    con = None
    cursor = None

    try:
        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            return jsonify({"message": "Invalid JSON data"}), 400

        required_fields = [
            "doctor_id", "doctor_name", "specialization",
            "phone", "salary", "experience"
        ]

        missing = [field for field in required_fields if field not in data]

        if missing:
            return jsonify({
                "message": f"Missing fields: {', '.join(missing)}"
            }), 400

        values = (
            int(data["doctor_id"]),
            str(data["doctor_name"]).strip(),
            str(data["specialization"]).strip(),
            str(data["phone"]).strip(),
            float(data["salary"]),
            int(data["experience"])
        )

        if values[4] < 0 or values[5] < 0:
            return jsonify({"message": "Invalid salary or experience"}), 400

        con = get_connection()
        cursor = con.cursor()

        cursor.execute("""
            INSERT INTO doctor
            (doctor_id, doctor_name, specialization,
             phone, salary, experience)
            VALUES (:1, :2, :3, :4, :5, :6)
        """, values)

        con.commit()

        return jsonify({
            "message": "Doctor registered successfully!"
        }), 201

    except (ValueError, TypeError) as e:
        if con:
            con.rollback()
        return jsonify({"message": f"Invalid input: {e}"}), 400

    except Exception as e:
        if con:
            con.rollback()
        return jsonify({"message": str(e)}), 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()


# VIEW DOCTORS
@app.route("/view_doctors")
def view_doctors():
    con = None
    cursor = None

    try:
        con = get_connection()
        cursor = con.cursor()

        cursor.execute("""
            SELECT doctor_id, doctor_name, specialization,
                   phone, salary, experience
            FROM doctor
            ORDER BY doctor_id
        """)

        doctors = cursor.fetchall()

        return render_template("view_doctors.html", doctors=doctors)

    except Exception as e:
        return f"Error loading doctors: {e}", 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()


# EDIT DOCTOR
@app.route("/edit_doctor/<int:doctor_id>", methods=["GET", "POST"])
def edit_doctor(doctor_id):
    con = None
    cursor = None

    try:
        con = get_connection()
        cursor = con.cursor()

        if request.method == "POST":
            data = request.form

            values = (
                data["doctor_name"].strip(),
                data["specialization"].strip(),
                data["phone"].strip(),
                float(data["salary"]),
                int(data["experience"]),
                doctor_id
            )

            if values[3] < 0 or values[4] < 0:
                return "Invalid salary or experience", 400

            cursor.execute("""
                UPDATE doctor
                SET doctor_name = :1,
                    specialization = :2,
                    phone = :3,
                    salary = :4,
                    experience = :5
                WHERE doctor_id = :6
            """, values)

            con.commit()

            return redirect("/view_doctors")

        cursor.execute("""
            SELECT doctor_id, doctor_name, specialization,
                   phone, salary, experience
            FROM doctor
            WHERE doctor_id = :1
        """, (doctor_id,))

        doctor = cursor.fetchone()

        if doctor is None:
            return "Doctor not found", 404

        return render_template("edit_doctor.html", doctor=doctor)

    except Exception as e:
        if con:
            con.rollback()
        return f"Error editing doctor: {e}", 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()


# DELETE DOCTOR
@app.route("/delete_doctor/<int:doctor_id>", methods=["POST"])
def delete_doctor(doctor_id):
    con = None
    cursor = None

    try:
        con = get_connection()
        cursor = con.cursor()

        cursor.execute("""
            DELETE FROM doctor WHERE doctor_id = :1
        """, (doctor_id,))

        if cursor.rowcount == 0:
            con.rollback()
            return "Doctor not found", 404

        con.commit()
        return redirect("/view_doctors")

    except Exception as e:
        if con:
            con.rollback()
        return f"Error deleting doctor: {e}", 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()


# ==========================================
# PATIENT MANAGEMENT
# ==========================================

# PATIENT PAGE
@app.route("/patient")
def patient_page():
    return render_template("patient.html")


# ADD PATIENT
@app.route("/add_patient", methods=["POST"])
def add_patient():
    con = None
    cursor = None

    try:
        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            return jsonify({"message": "Invalid JSON data"}), 400

        values = (
            int(data["patient_id"]),
            str(data["patient_name"]).strip(),
            int(data["age"]) if data.get("age") else None,
            str(data["gender"]).strip(),
            str(data["phone"]).strip()
        )

        if values[2] is not None and values[2] < 0:
            return jsonify({"message": "Invalid age"}), 400

        con = get_connection()
        cursor = con.cursor()

        cursor.execute("""
            INSERT INTO patient
            (patient_id, patient_name, age, gender, phone)
            VALUES (:1, :2, :3, :4, :5)
        """, values)

        con.commit()

        return jsonify({
            "message": "Patient registered successfully!"
        }), 201

    except (ValueError, TypeError, KeyError) as e:
        if con:
            con.rollback()
        return jsonify({"message": f"Invalid input: {e}"}), 400

    except Exception as e:
        if con:
            con.rollback()
        return jsonify({"message": str(e)}), 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()


# VIEW PATIENTS
@app.route("/view_patients")
def view_patients():
    con = None
    cursor = None

    try:
        con = get_connection()
        cursor = con.cursor()

        cursor.execute("""
            SELECT patient_id, patient_name, age, gender, phone
            FROM patient
            ORDER BY patient_id
        """)

        patients = cursor.fetchall()

        return render_template("view_patients.html", patients=patients)

    except Exception as e:
        return f"Error loading patients: {e}", 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()


# EDIT PATIENT
@app.route("/edit_patient/<int:patient_id>", methods=["GET", "POST"])
def edit_patient(patient_id):
    con = None
    cursor = None

    try:
        con = get_connection()
        cursor = con.cursor()

        if request.method == "POST":
            data = request.form

            values = (
                data["patient_name"].strip(),
                int(data["age"]) if data["age"] else None,
                data["gender"],
                data["phone"],
                patient_id
            )

            cursor.execute("""
                UPDATE patient
                SET patient_name = :1,
                    age = :2,
                    gender = :3,
                    phone = :4
                WHERE patient_id = :5
            """, values)

            con.commit()
            return redirect("/view_patients")

        cursor.execute("""
            SELECT patient_id, patient_name, age, gender, phone
            FROM patient
            WHERE patient_id = :1
        """, (patient_id,))

        patient = cursor.fetchone()

        if patient is None:
            return "Patient not found", 404

        return render_template("edit_patient.html", patient=patient)

    except Exception as e:
        if con:
            con.rollback()
        return f"Error editing patient: {e}", 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()


# DELETE PATIENT
@app.route("/delete_patient/<int:patient_id>", methods=["POST"])
def delete_patient(patient_id):
    con = None
    cursor = None

    try:
        con = get_connection()
        cursor = con.cursor()

        cursor.execute("""
            DELETE FROM patient WHERE patient_id = :1
        """, (patient_id,))

        if cursor.rowcount == 0:
            con.rollback()
            return "Patient not found", 404

        con.commit()
        return redirect("/view_patients")

    except Exception as e:
        if con:
            con.rollback()
        return f"Error deleting patient: {e}", 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()


# ==========================================
# APPOINTMENT MANAGEMENT
# ==========================================

# APPOINTMENT PAGE
@app.route("/appointment")
def appointment_page():
    return render_template("appointment.html")


# ADD APPOINTMENT
@app.route("/add_appointment", methods=["POST"])
def add_appointment():
    con = None
    cursor = None

    try:
        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            return jsonify({"message": "Invalid JSON data"}), 400

        appointment_date = datetime.strptime(
            data["appointment_date"], "%Y-%m-%d"
        )

        appointment_time = datetime.strptime(
            data["appointment_time"], "%H:%M"
        ).strftime("%I:%M %p").lower()

        values = (
            int(data["appointment_id"]),
            int(data["patient_id"]),
            int(data["doctor_id"]),
            appointment_date,
            appointment_time
        )

        con = get_connection()
        cursor = con.cursor()

        cursor.execute("""
            INSERT INTO appointment
            (appointment_id, patient_id, doctor_id,
             appointment_date, appointment_time)
            VALUES (:1, :2, :3, :4, :5)
        """, values)

        con.commit()

        return jsonify({
            "message": "Appointment booked successfully!"
        }), 201

    except (ValueError, TypeError, KeyError) as e:
        if con:
            con.rollback()
        return jsonify({"message": f"Invalid input: {e}"}), 400

    except Exception as e:
        if con:
            con.rollback()
        return jsonify({"message": str(e)}), 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()


# VIEW APPOINTMENTS
@app.route("/view_appointments")
def view_appointments():
    con = None
    cursor = None

    try:
        con = get_connection()
        cursor = con.cursor()

        cursor.execute("""
            SELECT appointment_id,
                   patient_id,
                   doctor_id,
                   TO_CHAR(appointment_date, 'DD-MON-YYYY'),
                   appointment_time
            FROM appointment
            ORDER BY appointment_id
        """)

        appointments = cursor.fetchall()

        return render_template(
            "view_appointments.html",
            appointments=appointments
        )

    except Exception as e:
        return f"Error loading appointments: {e}", 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()


# EDIT APPOINTMENT
@app.route("/edit_appointment/<int:appointment_id>", methods=["GET", "POST"])
def edit_appointment(appointment_id):
    con = None
    cursor = None

    try:
        con = get_connection()
        cursor = con.cursor()

        if request.method == "POST":
            data = request.form

            appointment_date = datetime.strptime(
                data["appointment_date"], "%Y-%m-%d"
            )

            appointment_time = datetime.strptime(
                data["appointment_time"], "%H:%M"
            ).strftime("%I:%M %p").lower()

            values = (
                int(data["patient_id"]),
                int(data["doctor_id"]),
                appointment_date,
                appointment_time,
                appointment_id
            )

            cursor.execute("""
                UPDATE appointment
                SET patient_id = :1,
                    doctor_id = :2,
                    appointment_date = :3,
                    appointment_time = :4
                WHERE appointment_id = :5
            """, values)

            con.commit()
            return redirect("/view_appointments")

        cursor.execute("""
            SELECT appointment_id, patient_id, doctor_id,
                   appointment_date, appointment_time
            FROM appointment
            WHERE appointment_id = :1
        """, (appointment_id,))

        appointment = cursor.fetchone()

        if appointment is None:
            return "Appointment not found", 404

        appointment_date = appointment[3].strftime("%Y-%m-%d")

        return render_template(
            "edit_appointment.html",
            appointment=appointment,
            appointment_date=appointment_date
        )

    except Exception as e:
        if con:
            con.rollback()
        return f"Error editing appointment: {e}", 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()


# DELETE APPOINTMENT
@app.route("/delete_appointment/<int:appointment_id>", methods=["POST"])
def delete_appointment(appointment_id):
    con = None
    cursor = None

    try:
        con = get_connection()
        cursor = con.cursor()

        cursor.execute("""
            DELETE FROM appointment
            WHERE appointment_id = :1
        """, (appointment_id,))

        if cursor.rowcount == 0:
            con.rollback()
            return "Appointment not found", 404

        con.commit()
        return redirect("/view_appointments")

    except Exception as e:
        if con:
            con.rollback()
        return f"Error deleting appointment: {e}", 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()


# ==========================================
# BILLING MANAGEMENT
# ==========================================

# BILLING PAGE
@app.route("/billing")
def billing_page():
    return render_template("billing.html")


# ADD BILL
@app.route("/add_bill", methods=["POST"])
def add_bill():
    con = None
    cursor = None

    try:
        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            return jsonify({"message": "Invalid JSON data"}), 400

        payment_status = str(data["payment_status"]).strip().lower()

        if payment_status not in ["paid", "pending"]:
            return jsonify({"message": "Invalid payment status"}), 400

        values = (
            int(data["bill_id"]),
            int(data["patient_id"]),
            int(data["appointment_id"]),
            float(data["amount"]),
            payment_status
        )

        if values[3] < 0:
            return jsonify({"message": "Amount cannot be negative"}), 400

        con = get_connection()
        cursor = con.cursor()

        cursor.execute("""
            INSERT INTO bill
            (bill_id, patient_id, appointment_id, amount, payment_status)
            VALUES (:1, :2, :3, :4, :5)
        """, values)

        con.commit()

        return jsonify({
            "message": "Bill generated successfully!"
        }), 201

    except (ValueError, TypeError, KeyError) as e:
        if con:
            con.rollback()
        return jsonify({"message": f"Invalid input: {e}"}), 400

    except Exception as e:
        if con:
            con.rollback()
        return jsonify({"message": str(e)}), 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()


# VIEW BILLS
@app.route("/view_bills")
def view_bills():
    con = None
    cursor = None

    try:
        con = get_connection()
        cursor = con.cursor()

        cursor.execute("""
            SELECT bill_id, patient_id, appointment_id,
                   amount, payment_status
            FROM bill
            ORDER BY bill_id
        """)

        bills = cursor.fetchall()

        return render_template("view_bills.html", bills=bills)

    except Exception as e:
        return f"Error loading bills: {e}", 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()


# EDIT BILL
@app.route("/edit_bill/<int:bill_id>", methods=["GET", "POST"])
def edit_bill(bill_id):
    con = None
    cursor = None

    try:
        con = get_connection()
        cursor = con.cursor()

        if request.method == "POST":
            data = request.form

            amount = float(data["amount"])
            payment_status = data["payment_status"].strip().lower()

            if amount < 0:
                return "Amount cannot be negative", 400

            if payment_status not in ["paid", "pending"]:
                return "Invalid payment status", 400

            cursor.execute("""
                UPDATE bill
                SET amount = :1,
                    payment_status = :2
                WHERE bill_id = :3
            """, (amount, payment_status, bill_id))

            con.commit()
            return redirect("/view_bills")

        cursor.execute("""
            SELECT bill_id, patient_id, appointment_id,
                   amount, payment_status
            FROM bill
            WHERE bill_id = :1
        """, (bill_id,))

        bill = cursor.fetchone()

        if bill is None:
            return "Bill not found", 404

        return render_template("edit_bill.html", bill=bill)

    except Exception as e:
        if con:
            con.rollback()
        return f"Error editing bill: {e}", 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()


# DELETE BILL
@app.route("/delete_bill/<int:bill_id>", methods=["POST"])
def delete_bill(bill_id):
    con = None
    cursor = None

    try:
        con = get_connection()
        cursor = con.cursor()

        cursor.execute("""
            DELETE FROM bill WHERE bill_id = :1
        """, (bill_id,))

        if cursor.rowcount == 0:
            con.rollback()
            return "Bill not found", 404

        con.commit()
        return redirect("/view_bills")

    except Exception as e:
        if con:
            con.rollback()
        return f"Error deleting bill: {e}", 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()


# ==========================================
# HOSPITAL DASHBOARD
# ==========================================

# HOSPITAL DASHBOARD
@app.route("/dashboard")
def dashboard():
    con = None
    cursor = None

    try:
        con = get_connection()
        cursor = con.cursor()

        cursor.execute("SELECT COUNT(*) FROM doctor")
        total_doctors = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM patient")
        total_patients = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM appointment")
        total_appointments = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM bill")
        total_bills = cursor.fetchone()[0]

        cursor.execute("""
            SELECT NVL(SUM(amount), 0)
            FROM bill
            WHERE LOWER(payment_status) = 'paid'
        """)
        total_revenue = cursor.fetchone()[0]

        return render_template(
            "dashboard.html",
            total_doctors=total_doctors,
            total_patients=total_patients,
            total_appointments=total_appointments,
            total_bills=total_bills,
            total_revenue=total_revenue
        )

    except Exception as e:
        return f"Dashboard Error: {e}", 500

    finally:
        if cursor:
            cursor.close()

        if con:
            con.close()


@app.route("/doctor_report")
def doctor_report():

    con = None
    cursor = None

    try:
        con = get_connection()
        cursor = con.cursor()

        cursor.execute("""
            SELECT
                d.doctor_id,
                d.doctor_name,
                d.specialization,
                COUNT(a.appointment_id)
            FROM doctor d
            LEFT JOIN appointment a
            ON d.doctor_id = a.doctor_id
            GROUP BY
                d.doctor_id,
                d.doctor_name,
                d.specialization
            ORDER BY d.doctor_id
        """)

        reports = cursor.fetchall()

        print("DOCTOR REPORT:", reports)

        return render_template(
            "doctor_report.html",
            reports=reports
        )

    except Exception as e:
        return f"Error: {e}", 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()
# DOCTOR-WISE APPOINTMENT REPORT
#=============
# RUN APPLICATION
# ========

# PATIENT REPORT
@app.route("/patient_report")
def patient_report():
    con = None
    cursor = None

    try:
        con = get_connection()
        cursor = con.cursor()

        cursor.execute("""
            SELECT patient_id, patient_name, age, gender, phone
            FROM patient
            ORDER BY patient_id
        """)

        patients = cursor.fetchall()

        return render_template(
            "patient_report.html",
            patients=patients
        )

    except Exception as e:
        return f"Error loading patient report: {e}", 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()


# BILLING REPORT
@app.route("/billing_report")
def billing_report():
    con = None
    cursor = None

    try:
        con = get_connection()
        cursor = con.cursor()

        cursor.execute("""
            SELECT bill_id,
                   patient_id,
                   appointment_id,
                   amount,
                   payment_status
            FROM bill
            ORDER BY bill_id
        """)

        bills = cursor.fetchall()

        return render_template(
            "billing_report.html",
            bills=bills
        )

    except Exception as e:
        return f"Error loading billing report: {e}", 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()



# MEDICAL RECORD PAGE
@app.route("/medical_record")
def medical_record_page():
    return render_template("medical_record.html")


# ADD MEDICAL RECORD
@app.route("/add_medical_record", methods=["POST"])
def add_medical_record():
    con = None
    cursor = None

    try:
        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            return jsonify({"message": "Invalid data"}), 400

        values = (
            int(data["record_id"]),
            int(data["patient_id"]),
            int(data["doctor_id"]),
            str(data["diagnosis"]).strip(),
            str(data["treatment"]).strip()
        )

        con = get_connection()
        cursor = con.cursor()

        cursor.execute("""
            INSERT INTO medical_record
            (record_id, patient_id, doctor_id, diagnosis, treatment)
            VALUES (:1, :2, :3, :4, :5)
        """, values)

        con.commit()

        return jsonify({
            "message": "Medical record added successfully!"
        }), 201

    except (ValueError, TypeError, KeyError) as e:
        return jsonify({"message": f"Invalid data: {e}"}), 400

    except Exception as e:
        if con:
            con.rollback()

        return jsonify({"message": str(e)}), 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()


# VIEW MEDICAL RECORDS
@app.route("/view_medical_records")
def view_medical_records():
    con = None
    cursor = None

    try:
        con = get_connection()
        cursor = con.cursor()

        cursor.execute("""
            SELECT record_id, patient_id, doctor_id,
                   diagnosis, treatment
            FROM medical_record
            ORDER BY record_id
        """)

        records = cursor.fetchall()

        return render_template(
            "view_medical_records.html",
            records=records
        )

    except Exception as e:
        return f"Error loading medical records: {e}", 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()


# EDIT MEDICAL RECORD
@app.route("/edit_medical_record/<int:record_id>",
           methods=["GET", "POST"])
def edit_medical_record(record_id):

    con = None
    cursor = None

    try:
        con = get_connection()
        cursor = con.cursor()

        if request.method == "POST":

            data = request.form

            values = (
                int(data["patient_id"]),
                int(data["doctor_id"]),
                data["diagnosis"].strip(),
                data["treatment"].strip(),
                record_id
            )

            cursor.execute("""
                UPDATE medical_record
                SET patient_id = :1,
                    doctor_id = :2,
                    diagnosis = :3,
                    treatment = :4
                WHERE record_id = :5
            """, values)

            if cursor.rowcount == 0:
                con.rollback()
                return "Medical record not found", 404

            con.commit()

            return redirect("/view_medical_records")

        cursor.execute("""
            SELECT record_id, patient_id, doctor_id,
                   diagnosis, treatment
            FROM medical_record
            WHERE record_id = :1
        """, (record_id,))

        record = cursor.fetchone()

        if record is None:
            return "Medical record not found", 404

        return render_template(
            "edit_medical_record.html",
            record=record
        )

    except (ValueError, TypeError, KeyError) as e:
        if con:
            con.rollback()
        return f"Invalid data: {e}", 400

    except Exception as e:
        if con:
            con.rollback()
        return f"Error editing medical record: {e}", 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()


# DELETE MEDICAL RECORD
@app.route("/delete_medical_record/<int:record_id>",
           methods=["POST"])
def delete_medical_record(record_id):

    con = None
    cursor = None

    try:
        con = get_connection()
        cursor = con.cursor()

        cursor.execute("""
            DELETE FROM medical_record
            WHERE record_id = :1
        """, (record_id,))

        if cursor.rowcount == 0:
            con.rollback()
            return "Medical record not found", 404

        con.commit()

        return redirect("/view_medical_records")

    except Exception as e:
        if con:
            con.rollback()

        return f"Error deleting medical record: {e}", 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()


# MEDICAL RECORDS REPORT WITH PATIENT AND DOCTOR NAMES
@app.route("/medical_report")
def medical_report():

    con = None
    cursor = None

    try:
        con = get_connection()
        cursor = con.cursor()

        cursor.execute("""
            SELECT
                m.record_id,
                p.patient_name,
                d.doctor_name,
                m.diagnosis,
                m.treatment
            FROM medical_record m
            JOIN patient p
                ON m.patient_id = p.patient_id
            JOIN doctor d
                ON m.doctor_id = d.doctor_id
            ORDER BY m.record_id
        """)

        records = cursor.fetchall()

        return render_template(
            "medical_report.html",
            records=records
        )

    except Exception as e:
        return f"Error loading medical report: {e}", 500

    finally:
        if cursor:
            cursor.close()

        if con:
            con.close()


@app.route("/medical_records")
def medical_records():
    con = None
    cursor = None

    try:
        con = get_connection()
        cursor = con.cursor()

        cursor.execute("""
            SELECT record_id, patient_id, doctor_id,
                   diagnosis, treatment
            FROM medical_record
            ORDER BY record_id
        """)

        records = cursor.fetchall()

        return render_template(
            "medical_records.html",
            records=records
        )

    except Exception as e:
        return f"Error loading medical records: {e}", 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()



@app.route("/patient_history")
def patient_history():
    con = None
    cursor = None

    try:
        con = get_connection()
        cursor = con.cursor()

        cursor.execute("""
            SELECT p.patient_id,
                   p.patient_name,
                   d.doctor_name,
                   m.diagnosis,
                   m.treatment
            FROM medical_record m
            JOIN patient p
                ON m.patient_id = p.patient_id
            JOIN doctor d
                ON m.doctor_id = d.doctor_id
            ORDER BY p.patient_id
        """)

        records = cursor.fetchall()

        return render_template(
            "patient_history.html",
            records=records
        )

    except Exception as e:
        return f"Error loading patient history: {e}", 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()



# ==========================================
# APPOINTMENT REPORT
# ==========================================
@app.route("/appointment_report")
def appointment_report():

    con = None
    cursor = None

    try:
        con = get_connection()
        cursor = con.cursor()

        cursor.execute("""
            SELECT
                a.appointment_id,
                p.patient_name,
                d.doctor_name,
                TO_CHAR(a.appointment_date, 'DD-MON-YYYY'),
                a.appointment_time
            FROM appointment a
            JOIN patient p
                ON a.patient_id = p.patient_id
            JOIN doctor d
                ON a.doctor_id = d.doctor_id
            ORDER BY a.appointment_date
        """)

        reports = cursor.fetchall()

        return render_template(
            "appointment_report.html",
            reports=reports
        )

    except Exception as e:
        return f"Appointment Report Error: {e}", 500

    finally:
        if cursor:
            cursor.close()
        if con:
            con.close()


from flask import session

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.context_processor
def inject_csrf_token():
    from flask_wtf.csrf import generate_csrf
    return dict(csrf_token=generate_csrf)
# ==========================================
# RUN APPLICATION
# ==========================================


if __name__ == "__main__":
    app.run(debug=False)
