"""
Hospital Patient Management System
====================================
Flask + SQLite (stdlib) — no external ORM required.
Tech: Python's built-in sqlite3 + Flask (already installed)

Run:   python app.py
Login: admin / admin123
"""

import sqlite3
import os
from datetime import datetime, date
from functools import wraps
from flask import (Flask, render_template, request,
                   redirect, url_for, flash, session, g)

app = Flask(__name__)
app.config['SECRET_KEY'] = 'medicare_hms_secret_2024'
DATABASE = os.path.join(os.path.dirname(__file__), 'hospital.db')

# ── DB helpers ──────────────────────────────────────────────────────────────

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

@app.teardown_appcontext
def close_db(exc=None):
    db = g.pop('db', None)
    if db: db.close()

def query(sql, args=(), one=False):
    cur = get_db().execute(sql, args)
    rv  = cur.fetchall()
    return (rv[0] if rv else None) if one else rv

def execute(sql, args=()):
    db  = get_db()
    cur = db.execute(sql, args)
    db.commit()
    return cur.lastrowid

# ── Schema ───────────────────────────────────────────────────────────────────

SCHEMA = """
CREATE TABLE IF NOT EXISTS admins (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS patients (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    age        INTEGER NOT NULL,
    gender     TEXT NOT NULL,
    phone      TEXT NOT NULL,
    address    TEXT NOT NULL,
    created_at TEXT DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS doctors (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    name             TEXT NOT NULL,
    specialization   TEXT NOT NULL,
    available_from   TEXT NOT NULL,
    available_to     TEXT NOT NULL,
    consultation_fee REAL DEFAULT 500,
    phone            TEXT,
    created_at       TEXT DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS appointments (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    doctor_id  INTEGER NOT NULL REFERENCES doctors(id)  ON DELETE CASCADE,
    date       TEXT NOT NULL,
    time       TEXT NOT NULL,
    status     TEXT DEFAULT 'Scheduled',
    notes      TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS prescriptions (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    appointment_id INTEGER NOT NULL REFERENCES appointments(id) ON DELETE CASCADE,
    medicines      TEXT NOT NULL,
    dosage         TEXT,
    notes          TEXT,
    created_at     TEXT DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS billing (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    appointment_id   INTEGER NOT NULL REFERENCES appointments(id) ON DELETE CASCADE,
    consultation_fee REAL DEFAULT 0,
    medicine_cost    REAL DEFAULT 0,
    amount           REAL NOT NULL,
    status           TEXT DEFAULT 'Unpaid',
    created_at       TEXT DEFAULT (datetime('now'))
);
"""

def init_db():
    db = sqlite3.connect(DATABASE)
    db.executescript(SCHEMA)
    db.commit()

    def count(t): return db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]

    if count('admins') == 0:
        db.execute("INSERT INTO admins(username,password) VALUES(?,?)", ('admin','admin123'))

    if count('doctors') == 0:
        db.executemany(
            "INSERT INTO doctors(name,specialization,available_from,available_to,consultation_fee,phone) VALUES(?,?,?,?,?,?)",
            [('Dr. Priya Sharma','Cardiologist','09:00','17:00',800,'9876543210'),
             ('Dr. Rahul Mehta','Neurologist','10:00','18:00',1000,'9876543211'),
             ('Dr. Anita Desai','Pediatrician','08:00','14:00',600,'9876543212'),
             ('Dr. Suresh Kumar','Orthopedic','11:00','19:00',700,'9876543213')])

    if count('patients') == 0:
        db.executemany(
            "INSERT INTO patients(name,age,gender,phone,address) VALUES(?,?,?,?,?)",
            [('Amit Joshi',35,'Male','9123456780','12 MG Road, Nashik'),
             ('Sunita Patil',28,'Female','9123456781','45 College Road, Pune'),
             ('Vikram Naik',52,'Male','9123456782','78 Station Road, Mumbai'),
             ('Meena Gupta',44,'Female','9123456783','33 Park Street, Nagpur')])

    db.commit()
    today_str = date.today().isoformat()

    if count('appointments') == 0:
        for pid,did,t,st in [(1,1,'10:00','Scheduled'),(2,3,'11:00','Completed'),(3,2,'14:00','Scheduled')]:
            db.execute("INSERT INTO appointments(patient_id,doctor_id,date,time,status) VALUES(?,?,?,?,?)",
                       (pid,did,today_str,t,st))
        db.commit()
        for aid,fee,mc,st in [(1,800,0,'Unpaid'),(2,600,150,'Paid'),(3,1000,0,'Unpaid')]:
            db.execute("INSERT INTO billing(appointment_id,consultation_fee,medicine_cost,amount,status) VALUES(?,?,?,?,?)",
                       (aid,fee,mc,fee+mc,st))
        db.execute("INSERT INTO prescriptions(appointment_id,medicines,dosage,notes) VALUES(?,?,?,?)",
                   (2,'Paracetamol 500mg, Vitamin C 1000mg',
                    '1 tablet twice daily after meals',
                    'Rest for 2 days. Follow-up after 1 week.'))
        db.commit()
    db.close()

# ── Auth ─────────────────────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('admin_logged_in'):
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

@app.context_processor
def inject_today():
    return dict(today=date.today().isoformat())

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        u = request.form.get('username','').strip()
        p = request.form.get('password','').strip()
        admin = query("SELECT * FROM admins WHERE username=? AND password=?",(u,p),one=True)
        if admin:
            session['admin_logged_in'] = True
            session['admin_username']  = u
            flash(f'Welcome back, {u}!','success')
            return redirect(url_for('dashboard'))
        flash('Invalid credentials.','danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.','info')
    return redirect(url_for('login'))

# ── Dashboard ────────────────────────────────────────────────────────────────

@app.route('/')
@login_required
def dashboard():
    stats = {
        'patients':      query("SELECT COUNT(*) c FROM patients",one=True)['c'],
        'doctors':       query("SELECT COUNT(*) c FROM doctors",one=True)['c'],
        'appointments':  query("SELECT COUNT(*) c FROM appointments",one=True)['c'],
        'pending_bills': query("SELECT COUNT(*) c FROM billing WHERE status='Unpaid'",one=True)['c'],
    }
    upcoming = query("""SELECT a.*,p.name patient_name,p.phone patient_phone,
                               d.name doctor_name,d.specialization
                        FROM appointments a
                        JOIN patients p ON p.id=a.patient_id
                        JOIN doctors d ON d.id=a.doctor_id
                        WHERE a.date>=? AND a.status='Scheduled'
                        ORDER BY a.date,a.time LIMIT 5""", (date.today().isoformat(),))
    return render_template('dashboard.html', stats=stats, upcoming=upcoming)

# ── Patients ─────────────────────────────────────────────────────────────────

@app.route('/patients')
@login_required
def patients():
    search = request.args.get('search','').strip()
    if search:
        rows = query("SELECT * FROM patients WHERE name LIKE ? OR phone LIKE ? ORDER BY id DESC",
                     (f'%{search}%',f'%{search}%'))
    else:
        rows = query("SELECT * FROM patients ORDER BY id DESC")
    return render_template('patients.html', patients=rows, search=search)

@app.route('/patients/add', methods=['GET','POST'])
@login_required
def add_patient():
    if request.method == 'POST':
        name=request.form.get('name','').strip()
        age=request.form.get('age','').strip()
        gender=request.form.get('gender','').strip()
        phone=request.form.get('phone','').strip()
        address=request.form.get('address','').strip()
        errors=[]
        if not name: errors.append('Name is required.')
        if not age or not age.isdigit() or int(age)<=0: errors.append('Valid age required.')
        if not gender: errors.append('Gender is required.')
        if not phone: errors.append('Phone is required.')
        if not address: errors.append('Address is required.')
        if errors:
            for e in errors: flash(e,'danger')
            return render_template('add_patient.html',form_data=request.form)
        execute("INSERT INTO patients(name,age,gender,phone,address) VALUES(?,?,?,?,?)",
                (name,int(age),gender,phone,address))
        flash(f'Patient "{name}" registered!','success')
        return redirect(url_for('patients'))
    return render_template('add_patient.html',form_data={})

@app.route('/patients/edit/<int:pid>', methods=['GET','POST'])
@login_required
def edit_patient(pid):
    p = query("SELECT * FROM patients WHERE id=?",(pid,),one=True)
    if not p: flash('Not found.','danger'); return redirect(url_for('patients'))
    if request.method == 'POST':
        execute("UPDATE patients SET name=?,age=?,gender=?,phone=?,address=? WHERE id=?",
                (request.form['name'],int(request.form['age']),request.form['gender'],
                 request.form['phone'],request.form['address'],pid))
        flash('Patient updated!','success')
        return redirect(url_for('patients'))
    return render_template('edit_patient.html',patient=p)

@app.route('/patients/delete/<int:pid>', methods=['POST'])
@login_required
def delete_patient(pid):
    p = query("SELECT name FROM patients WHERE id=?",(pid,),one=True)
    execute("DELETE FROM patients WHERE id=?",(pid,))
    flash(f'Patient "{p["name"] if p else ""}" deleted.','warning')
    return redirect(url_for('patients'))

@app.route('/patients/<int:pid>/history')
@login_required
def patient_history(pid):
    patient = query("SELECT * FROM patients WHERE id=?",(pid,),one=True)
    if not patient: flash('Not found.','danger'); return redirect(url_for('patients'))
    appts = query("""SELECT a.*,d.name doctor_name,d.specialization,
                            pr.medicines,pr.dosage,pr.notes rx_notes,
                            b.amount,b.status bill_status
                     FROM appointments a
                     JOIN doctors d ON d.id=a.doctor_id
                     LEFT JOIN prescriptions pr ON pr.appointment_id=a.id
                     LEFT JOIN billing b ON b.appointment_id=a.id
                     WHERE a.patient_id=? ORDER BY a.date DESC""",(pid,))
    return render_template('patient_history.html',patient=patient,appointments=appts)

# ── Doctors ──────────────────────────────────────────────────────────────────

@app.route('/doctors')
@login_required
def doctors():
    rows = query("""SELECT d.*,COUNT(a.id) appt_count FROM doctors d
                    LEFT JOIN appointments a ON a.doctor_id=d.id
                    GROUP BY d.id ORDER BY d.name""")
    return render_template('doctors.html',doctors=rows)

@app.route('/doctors/add', methods=['GET','POST'])
@login_required
def add_doctor():
    if request.method == 'POST':
        name=request.form.get('name','').strip()
        spec=request.form.get('specialization','').strip()
        afrom=request.form.get('available_from','').strip()
        ato=request.form.get('available_to','').strip()
        fee=request.form.get('consultation_fee','500').strip()
        phone=request.form.get('phone','').strip()
        if not all([name,spec,afrom,ato]):
            flash('All required fields must be filled.','danger')
            return render_template('add_doctor.html',form_data=request.form)
        execute("INSERT INTO doctors(name,specialization,available_from,available_to,consultation_fee,phone) VALUES(?,?,?,?,?,?)",
                (name,spec,afrom,ato,float(fee or 500),phone))
        flash(f'Dr. {name} added!','success')
        return redirect(url_for('doctors'))
    return render_template('add_doctor.html',form_data={})

@app.route('/doctors/edit/<int:did>', methods=['GET','POST'])
@login_required
def edit_doctor(did):
    d = query("SELECT * FROM doctors WHERE id=?",(did,),one=True)
    if not d: flash('Not found.','danger'); return redirect(url_for('doctors'))
    if request.method == 'POST':
        execute("UPDATE doctors SET name=?,specialization=?,available_from=?,available_to=?,consultation_fee=?,phone=? WHERE id=?",
                (request.form['name'],request.form['specialization'],
                 request.form['available_from'],request.form['available_to'],
                 float(request.form.get('consultation_fee',500)),
                 request.form.get('phone',''),did))
        flash('Doctor updated!','success')
        return redirect(url_for('doctors'))
    return render_template('edit_doctor.html',doctor=d)

@app.route('/doctors/delete/<int:did>', methods=['POST'])
@login_required
def delete_doctor(did):
    d = query("SELECT name FROM doctors WHERE id=?",(did,),one=True)
    execute("DELETE FROM doctors WHERE id=?",(did,))
    flash(f'Dr. {d["name"] if d else ""} removed.','warning')
    return redirect(url_for('doctors'))

# ── Appointments ─────────────────────────────────────────────────────────────

@app.route('/appointments')
@login_required
def appointments():
    fd=request.args.get('filter_date','').strip()
    fs=request.args.get('filter_status','').strip()
    sql="""SELECT a.*,p.name patient_name,p.phone patient_phone,
                  d.name doctor_name,d.specialization,
                  b.amount,b.status bill_status
           FROM appointments a
           JOIN patients p ON p.id=a.patient_id
           JOIN doctors d ON d.id=a.doctor_id
           LEFT JOIN billing b ON b.appointment_id=a.id WHERE 1=1"""
    args=[]
    if fd: sql+=" AND a.date=?"; args.append(fd)
    if fs: sql+=" AND a.status=?"; args.append(fs)
    sql+=" ORDER BY a.date,a.time"
    return render_template('appointments.html',appointments=query(sql,args),
                           filter_date=fd,filter_status=fs)

@app.route('/appointments/add', methods=['GET','POST'])
@login_required
def add_appointment():
    pl=query("SELECT * FROM patients ORDER BY name")
    dl=query("SELECT * FROM doctors ORDER BY name")
    if request.method == 'POST':
        pid=request.form.get('patient_id','').strip()
        did=request.form.get('doctor_id','').strip()
        dt=request.form.get('date','').strip()
        tm=request.form.get('time','').strip()
        notes=request.form.get('notes','').strip()
        if not all([pid,did,dt,tm]):
            flash('All fields required.','danger')
            return render_template('add_appointment.html',patients=pl,doctors=dl,form_data=request.form)
        conflict=query("SELECT id FROM appointments WHERE doctor_id=? AND date=? AND time=? AND status!='Cancelled'",
                       (did,dt,tm),one=True)
        if conflict:
            flash('⚠️ This doctor already has an appointment at that date and time!','danger')
            return render_template('add_appointment.html',patients=pl,doctors=dl,form_data=request.form)
        aid=execute("INSERT INTO appointments(patient_id,doctor_id,date,time,notes) VALUES(?,?,?,?,?)",
                    (pid,did,dt,tm,notes))
        doc=query("SELECT consultation_fee FROM doctors WHERE id=?",(did,),one=True)
        fee=doc['consultation_fee'] if doc else 500
        execute("INSERT INTO billing(appointment_id,consultation_fee,medicine_cost,amount,status) VALUES(?,?,0,?,'Unpaid')",
                (aid,fee,fee))
        flash('Appointment booked! Bill auto-generated.','success')
        return redirect(url_for('appointments'))
    return render_template('add_appointment.html',patients=pl,doctors=dl,form_data={})

@app.route('/appointments/edit/<int:aid>', methods=['GET','POST'])
@login_required
def edit_appointment(aid):
    appt=query("SELECT * FROM appointments WHERE id=?",(aid,),one=True)
    pl=query("SELECT * FROM patients ORDER BY name")
    dl=query("SELECT * FROM doctors ORDER BY name")
    if not appt: flash('Not found.','danger'); return redirect(url_for('appointments'))
    if request.method == 'POST':
        execute("UPDATE appointments SET patient_id=?,doctor_id=?,date=?,time=?,status=?,notes=? WHERE id=?",
                (request.form['patient_id'],request.form['doctor_id'],
                 request.form['date'],request.form['time'],
                 request.form.get('status','Scheduled'),
                 request.form.get('notes',''),aid))
        flash('Appointment updated!','success')
        return redirect(url_for('appointments'))
    return render_template('edit_appointment.html',appt=appt,patients=pl,doctors=dl)

@app.route('/appointments/delete/<int:aid>', methods=['POST'])
@login_required
def delete_appointment(aid):
    execute("DELETE FROM appointments WHERE id=?",(aid,))
    flash('Appointment deleted.','warning')
    return redirect(url_for('appointments'))

# ── Prescriptions ─────────────────────────────────────────────────────────────

@app.route('/prescriptions')
@login_required
def prescriptions():
    rows=query("""SELECT pr.*,p.name patient_name,p.phone patient_phone,
                         d.name doctor_name,d.specialization,
                         a.date appt_date,a.time appt_time
                  FROM prescriptions pr
                  JOIN appointments a ON a.id=pr.appointment_id
                  JOIN patients p ON p.id=a.patient_id
                  JOIN doctors d ON d.id=a.doctor_id
                  ORDER BY pr.created_at DESC""")
    return render_template('prescriptions.html',prescriptions=rows)

@app.route('/prescriptions/add', methods=['GET','POST'])
@login_required
def add_prescription():
    available=query("""SELECT a.*,p.name patient_name,d.name doctor_name
                       FROM appointments a
                       JOIN patients p ON p.id=a.patient_id
                       JOIN doctors d ON d.id=a.doctor_id
                       WHERE a.status IN ('Scheduled','Completed')
                         AND a.id NOT IN (SELECT appointment_id FROM prescriptions)
                       ORDER BY a.date DESC""")
    if request.method == 'POST':
        aid=request.form.get('appointment_id','').strip()
        meds=request.form.get('medicines','').strip()
        dosage=request.form.get('dosage','').strip()
        notes=request.form.get('notes','').strip()
        mc=float(request.form.get('medicine_cost',0) or 0)
        if not aid or not meds:
            flash('Appointment and medicines required.','danger')
            return render_template('add_prescription.html',appointments=available,form_data=request.form)
        execute("INSERT INTO prescriptions(appointment_id,medicines,dosage,notes) VALUES(?,?,?,?)",
                (aid,meds,dosage,notes))
        execute("UPDATE appointments SET status='Completed' WHERE id=?",(aid,))
        if mc > 0:
            b=query("SELECT * FROM billing WHERE appointment_id=?",(aid,),one=True)
            if b:
                execute("UPDATE billing SET medicine_cost=?,amount=? WHERE appointment_id=?",
                        (mc,b['consultation_fee']+mc,aid))
        flash('Prescription added!','success')
        return redirect(url_for('prescriptions'))
    return render_template('add_prescription.html',appointments=available,form_data={})

@app.route('/prescriptions/edit/<int:rxid>', methods=['GET','POST'])
@login_required
def edit_prescription(rxid):
    rx=query("""SELECT pr.*,a.date appt_date,a.time appt_time,
                       p.name patient_name,d.name doctor_name
                FROM prescriptions pr
                JOIN appointments a ON a.id=pr.appointment_id
                JOIN patients p ON p.id=a.patient_id
                JOIN doctors d ON d.id=a.doctor_id
                WHERE pr.id=?""",(rxid,),one=True)
    if not rx: flash('Not found.','danger'); return redirect(url_for('prescriptions'))
    if request.method == 'POST':
        execute("UPDATE prescriptions SET medicines=?,dosage=?,notes=? WHERE id=?",
                (request.form['medicines'],request.form.get('dosage',''),
                 request.form.get('notes',''),rxid))
        flash('Prescription updated!','success')
        return redirect(url_for('prescriptions'))
    return render_template('edit_prescription.html',rx=rx)

@app.route('/prescriptions/delete/<int:rxid>', methods=['POST'])
@login_required
def delete_prescription(rxid):
    execute("DELETE FROM prescriptions WHERE id=?",(rxid,))
    flash('Prescription deleted.','warning')
    return redirect(url_for('prescriptions'))

# ── Billing ───────────────────────────────────────────────────────────────────

@app.route('/billing')
@login_required
def billing():
    fs=request.args.get('status','').strip()
    sql="""SELECT b.*,p.name patient_name,d.name doctor_name,
                  a.date appt_date,a.time appt_time
           FROM billing b
           JOIN appointments a ON a.id=b.appointment_id
           JOIN patients p ON p.id=a.patient_id
           JOIN doctors d ON d.id=a.doctor_id"""
    args=[]
    if fs: sql+=" WHERE b.status=?"; args.append(fs)
    sql+=" ORDER BY b.created_at DESC"
    bills=query(sql,args)
    total=query("SELECT COALESCE(SUM(amount),0) t FROM billing WHERE status='Paid'",one=True)['t']
    return render_template('billing.html',bills=bills,filter_status=fs,total_revenue=total)

@app.route('/billing/pay/<int:bid>', methods=['POST'])
@login_required
def mark_paid(bid):
    execute("UPDATE billing SET status='Paid' WHERE id=?",(bid,))
    flash('Payment recorded!','success')
    return redirect(url_for('billing'))

@app.route('/billing/edit/<int:bid>', methods=['GET','POST'])
@login_required
def edit_bill(bid):
    bill=query("""SELECT b.*,p.name patient_name FROM billing b
                  JOIN appointments a ON a.id=b.appointment_id
                  JOIN patients p ON p.id=a.patient_id
                  WHERE b.id=?""",(bid,),one=True)
    if not bill: flash('Not found.','danger'); return redirect(url_for('billing'))
    if request.method == 'POST':
        cf=float(request.form.get('consultation_fee',0))
        mc=float(request.form.get('medicine_cost',0))
        st=request.form.get('status','Unpaid')
        execute("UPDATE billing SET consultation_fee=?,medicine_cost=?,amount=?,status=? WHERE id=?",
                (cf,mc,cf+mc,st,bid))
        flash('Bill updated!','success')
        return redirect(url_for('billing'))
    return render_template('edit_bill.html',bill=bill)

@app.route('/billing/invoice/<int:bid>')
@login_required
def invoice(bid):
    bill=query("""SELECT b.*,p.name patient_name,p.age,p.gender,
                         p.phone patient_phone,p.address,
                         d.name doctor_name,d.specialization,
                         a.date appt_date,a.time appt_time,a.status appt_status,
                         pr.medicines,pr.dosage,pr.notes rx_notes
                  FROM billing b
                  JOIN appointments a ON a.id=b.appointment_id
                  JOIN patients p ON p.id=a.patient_id
                  JOIN doctors d ON d.id=a.doctor_id
                  LEFT JOIN prescriptions pr ON pr.appointment_id=a.id
                  WHERE b.id=?""",(bid,),one=True)
    if not bill: flash('Not found.','danger'); return redirect(url_for('billing'))
    return render_template('invoice.html',bill=bill)

# ── Run ───────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    init_db()
    print("\n✅  MediCare HMS running!")
    print("🌐  http://127.0.0.1:5000")
    print("🔑  admin / admin123\n")
    app.run(debug=True)
