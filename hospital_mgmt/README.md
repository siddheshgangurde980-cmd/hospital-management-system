# 🏥 MediCare — Hospital Patient Management System

A complete, full-stack Hospital Management System built with **Flask + SQLite + Bootstrap**.

---

## 📁 Project Structure

```
hospital_mgmt/
├── app.py                        # Main Flask app (routes + models)
├── requirements.txt              # Python dependencies
├── README.md
├── instance/
│   └── hospital.db               # SQLite database (auto-created)
├── static/
│   ├── css/style.css             # Custom design system
│   └── js/main.js                # JS utilities
└── templates/
    ├── base.html                 # Layout with navbar
    ├── login.html                # Admin login
    ├── dashboard.html            # Stats + quick actions
    ├── patients.html             # Patient list + search
    ├── add_patient.html          # Register patient
    ├── edit_patient.html         # Edit patient
    ├── patient_history.html      # Medical history timeline
    ├── doctors.html              # Doctor cards
    ├── add_doctor.html           # Add doctor
    ├── edit_doctor.html          # Edit doctor
    ├── appointments.html         # Appointments + date filter
    ├── add_appointment.html      # Book appointment
    ├── edit_appointment.html     # Edit appointment
    ├── prescriptions.html        # Prescription cards
    ├── add_prescription.html     # Add prescription
    ├── edit_prescription.html    # Edit prescription
    ├── billing.html              # Billing table
    ├── edit_bill.html            # Edit bill
    └── invoice.html              # Printable invoice
```

---

## ⚡ Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the app

```bash
python app.py
```

### 3. Open in browser

```
http://127.0.0.1:5000
```

### 4. Login

| Username | Password  |
|----------|-----------|
| admin    | admin123  |

---

## ✅ Features

| Module        | Features                                                       |
|---------------|----------------------------------------------------------------|
| **Auth**      | Admin login/logout, session management                         |
| **Dashboard** | Stats cards, upcoming appointments, quick action buttons       |
| **Patients**  | Register, edit, delete, search by name/phone, medical history  |
| **Doctors**   | Add, edit, delete, view specialization + schedule              |
| **Appointments** | Book, edit, delete, filter by date/status, double-booking prevention |
| **Prescriptions** | Add, edit, delete, linked to appointments, medicine cost tracking |
| **Billing**   | Auto-generated on booking, mark paid, edit amounts, print invoice |

---

## 🗄️ Database Schema

```
patients     → id, name, age, gender, phone, address, created_at
doctors      → id, name, specialization, available_from, available_to, consultation_fee, phone
appointments → id, patient_id, doctor_id, date, time, status, notes
prescriptions→ id, appointment_id, medicines, dosage, notes
billing      → id, appointment_id, consultation_fee, medicine_cost, amount, status
admins       → id, username, password
```

---

## 🎨 Tech Stack

- **Backend:** Python 3.10+, Flask 3.0, SQLAlchemy 2.0
- **Database:** SQLite (auto-created on first run)
- **Frontend:** HTML5, Bootstrap 5.3, Bootstrap Icons
- **Fonts:** Playfair Display + DM Sans (Google Fonts)

---

## 📝 Sample Data

On first run, the app auto-seeds:
- 1 admin user (admin / admin123)
- 4 doctors across different specializations
- 4 patients
- 3 appointments (2 scheduled, 1 completed)
- 1 prescription (for the completed appointment)
- Billing records for all appointments
