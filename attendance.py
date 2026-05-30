import cv2
import numpy as np
import mysql.connector
from datetime import datetime
import os
import sys

# openpyxl Excel export
try:
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    EXCEL_AVAILABLE = True
except ImportError:
    EXCEL_AVAILABLE = False

# db configure
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "Aravi@123",   
    "database": "face_attendance"
}

DATASET_DIR  = "dataset"
TRAINER_FILE = "trainer/trainer.yml"
EXCEL_DIR    = "attendance_sheets"



#db helper
def get_connection():
    return mysql.connector.connect(**DB_CONFIG)


def init_db():
    conn = mysql.connector.connect(
        host=DB_CONFIG["host"],
        user=DB_CONFIG["user"],
        password=DB_CONFIG["password"]
    )
    cur = conn.cursor()
    cur.execute(f"CREATE DATABASE IF NOT EXISTS {DB_CONFIG['database']}")
    cur.execute(f"USE {DB_CONFIG['database']}")
    cur.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id         INT AUTO_INCREMENT PRIMARY KEY,
            name       VARCHAR(100) NOT NULL,
            roll_no    VARCHAR(50)  NOT NULL UNIQUE,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id         INT AUTO_INCREMENT PRIMARY KEY,
            student_id INT NOT NULL,
            date       DATE NOT NULL,
            time       TIME NOT NULL,
            status     VARCHAR(20) DEFAULT 'Present',
            FOREIGN KEY (student_id) REFERENCES students(id),
            UNIQUE KEY unique_daily (student_id, date)
        )
    """)
    conn.commit()
    cur.close()
    conn.close()
    print("✅  Database initialised.")


#  EXCEL EXPORT HELP
def _style_header_cell(cell, bg_color="1F4E79", font_color="FFFFFF"):
    cell.font      = Font(bold=True, color=font_color, name="Arial", size=11)
    cell.fill      = PatternFill("solid", start_color=bg_color)
    cell.alignment = Alignment(horizontal="center", vertical="center")
    thin = Side(style="thin", color="000000")
    cell.border = Border(left=thin, right=thin, top=thin, bottom=thin)


def _style_data_cell(cell, bg_color="FFFFFF"):
    cell.font      = Font(name="Arial", size=10)
    cell.fill      = PatternFill("solid", start_color=bg_color)
    cell.alignment = Alignment(horizontal="center", vertical="center")
    thin = Side(style="thin", color="CCCCCC")
    cell.border = Border(left=thin, right=thin, top=thin, bottom=thin)


def export_attendance_to_excel(date_str=None, auto=False):
    """Export attendance for a given date (or today) to a formatted Excel file."""
    if not EXCEL_AVAILABLE:
        print("⚠️  openpyxl not installed. Run: pip install openpyxl")
        return None

    date_str = date_str or datetime.now().strftime("%Y-%m-%d")
    os.makedirs(EXCEL_DIR, exist_ok=True)

    conn = get_connection()
    cur  = conn.cursor()

    # Fetch attendance records
    cur.execute("""
        SELECT s.name, s.roll_no, a.date, a.time, a.status
        FROM attendance a
        JOIN students s ON a.student_id = s.id
        WHERE a.date = %s
        ORDER BY a.time
    """, (date_str,))
    records = cur.fetchall()

    # Fetch all students to mark absent ones
    cur.execute("SELECT name, roll_no FROM students ORDER BY name")
    all_students = {row[1]: row[0] for row in cur.fetchall()}
    cur.close()
    conn.close()

    # Build present set
    present_rolls = {row[1] for row in records}

    # Create workbook
    wb = Workbook()
    ws = wb.active
    ws.title = f"Attendance {date_str}"

    # Title row
    ws.merge_cells("A1:E1")
    title_cell = ws["A1"]
    title_cell.value     = f"Smart Face Attendance Report — {date_str}"
    title_cell.font      = Font(bold=True, name="Arial", size=14, color="1F4E79")
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 30

    # Generated info
    ws.merge_cells("A2:E2")
    info_cell = ws["A2"]
    info_cell.value     = f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}   |   Total students: {len(all_students)}   |   Present: {len(present_rolls)}   |   Absent: {len(all_students) - len(present_rolls)}"
    info_cell.font      = Font(name="Arial", size=9, color="666666")
    info_cell.alignment = Alignment(horizontal="center")
    ws.row_dimensions[2].height = 18

    #Blank row
    ws.row_dimensions[3].height = 6

    #Headers
    headers = ["#", "Student Name", "Roll Number", "Time", "Status"]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=4, column=col, value=header)
        _style_header_cell(cell)
    ws.row_dimensions[4].height = 22

    #Data rows — present students first
    row_num = 5
    serial  = 1
    GREEN   = "E2EFDA"
    RED     = "FFDCE1"
    ALT     = "F2F2F2"

    # Present
    for name, roll, date, time, status in records:
        bg = GREEN if row_num % 2 == 0 else "FFFFFF"
        values = [serial, name, roll, str(time), "✔ Present"]
        for col, val in enumerate(values, 1):
            cell = ws.cell(row=row_num, column=col, value=val)
            _style_data_cell(cell, bg_color=GREEN)
            if col == 5:
                cell.font = Font(name="Arial", size=10, color="375623", bold=True)
        ws.row_dimensions[row_num].height = 18
        serial  += 1
        row_num += 1

    # Absent
    for roll, name in all_students.items():
        if roll not in present_rolls:
            values = [serial, name, roll, "—", "✘ Absent"]
            for col, val in enumerate(values, 1):
                cell = ws.cell(row=row_num, column=col, value=val)
                _style_data_cell(cell, bg_color=RED)
                if col == 5:
                    cell.font = Font(name="Arial", size=10, color="9C0006", bold=True)
            ws.row_dimensions[row_num].height = 18
            serial  += 1
            row_num += 1

    # Summary row
    row_num += 1
    ws.merge_cells(f"A{row_num}:C{row_num}")
    sum_cell = ws.cell(row=row_num, column=1, value="Summary")
    _style_header_cell(sum_cell, bg_color="2E75B6")
    ws.cell(row=row_num, column=4, value=f"Present: {len(present_rolls)}/{len(all_students)}")
    ws.cell(row=row_num, column=4).font = Font(bold=True, name="Arial", size=10, color="375623")
    ws.cell(row=row_num, column=5, value=f"Absent: {len(all_students)-len(present_rolls)}/{len(all_students)}")
    ws.cell(row=row_num, column=5).font = Font(bold=True, name="Arial", size=10, color="9C0006")

    # Column widths
    ws.column_dimensions["A"].width = 6
    ws.column_dimensions["B"].width = 24
    ws.column_dimensions["C"].width = 16
    ws.column_dimensions["D"].width = 12
    ws.column_dimensions["E"].width = 14

    # Freeze header
    ws.freeze_panes = "A5"

    # Save
    filename    = f"Attendance_{date_str}.xlsx"
    output_path = os.path.join(EXCEL_DIR, filename)
    wb.save(output_path)
    print(f"\n📊  Excel sheet saved → {output_path}")
    return output_path


# ══════════════════════════════════════════
#  1. REGISTER A NEW STUDENT
# ══════════════════════════════════════════
def register_student():
    name    = input("Enter student name   : ").strip()
    roll_no = input("Enter roll number    : ").strip()

    conn = get_connection()
    cur  = conn.cursor()
    try:
        cur.execute("INSERT INTO students (name, roll_no) VALUES (%s, %s)", (name, roll_no))
        conn.commit()
        student_id = cur.lastrowid
        print(f"✅  Student registered with ID {student_id}")
    except mysql.connector.errors.IntegrityError:
        print("⚠️  Roll number already exists. Fetching existing record…")
        cur.execute("SELECT id FROM students WHERE roll_no = %s", (roll_no,))
        student_id = cur.fetchone()[0]
    finally:
        cur.close()
        conn.close()

    _capture_faces(student_id, name)


def _capture_faces(student_id, name):
    os.makedirs(DATASET_DIR, exist_ok=True)
    cap      = cv2.VideoCapture(0)
    detector = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )
    count = 0
    print(f"\n📷  Capturing face samples for {name}. Look at the camera…")
    print("     Press  Q  to stop early.\n")

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        gray  = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = detector.detectMultiScale(gray, 1.3, 5)
        for (x, y, w, h) in faces:
            count += 1
            cv2.imwrite(f"{DATASET_DIR}/User.{student_id}.{count}.jpg", gray[y:y+h, x:x+w])
            cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
            cv2.putText(frame, f"Samples: {count}/50", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
        cv2.imshow("Capturing Faces — press Q to quit", frame)
        if cv2.waitKey(1) & 0xFF == ord('q') or count >= 50:
            break

    cap.release()
    cv2.destroyAllWindows()
    print(f"✅  {count} face samples saved for {name}.")


# ══════════════════════════════════════════
#  2. TRAIN THE MODEL
# ══════════════════════════════════════════
def train_model():
    os.makedirs("trainer", exist_ok=True)
    recognizer = cv2.face.LBPHFaceRecognizer_create()
    detector   = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )
    faces, ids = [], []
    images = [f for f in os.listdir(DATASET_DIR) if f.endswith(".jpg")]
    if not images:
        print("⚠️  No face samples found. Register students first.")
        return
    print(f"🔄  Training on {len(images)} images…")
    for img_name in images:
        img        = cv2.imread(os.path.join(DATASET_DIR, img_name), cv2.IMREAD_GRAYSCALE)
        student_id = int(img_name.split(".")[1])
        detected   = detector.detectMultiScale(img, 1.3, 5)
        if len(detected) == 0:
            faces.append(img); ids.append(student_id)
        else:
            for (x, y, w, h) in detected:
                faces.append(img[y:y+h, x:x+w]); ids.append(student_id)
    recognizer.train(faces, np.array(ids))
    recognizer.write(TRAINER_FILE)
    print(f"✅  Model trained and saved to {TRAINER_FILE}")


# ══════════════════════════════════════════
#  3. MARK ATTENDANCE + AUTO EXCEL EXPORT
# ══════════════════════════════════════════
def mark_attendance():
    if not os.path.exists(TRAINER_FILE):
        print("⚠️  Trainer file not found. Please train the model first.")
        return

    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.read(TRAINER_FILE)
    detector   = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )

    conn = get_connection()
    cur  = conn.cursor()
    cur.execute("SELECT id, name FROM students")
    student_map  = {row[0]: row[1] for row in cur.fetchall()}
    marked_today = set()
    today_date   = datetime.now().strftime("%Y-%m-%d")
    cap          = cv2.VideoCapture(0)

    print("\n🎥  Attendance mode active. Press  Q  to stop.\n")

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        gray  = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = detector.detectMultiScale(gray, 1.3, 5)

        for (x, y, w, h) in faces:
            label, confidence = recognizer.predict(gray[y:y+h, x:x+w])
            if confidence < 70:
                name  = student_map.get(label, "Unknown")
                color = (0, 255, 0)
                if label not in marked_today:
                    now = datetime.now()
                    try:
                        cur.execute(
                            "INSERT INTO attendance (student_id, date, time) VALUES (%s, %s, %s)",
                            (label, now.strftime("%Y-%m-%d"), now.strftime("%H:%M:%S"))
                        )
                        conn.commit()
                        marked_today.add(label)
                        print(f"  ✅  Marked → {name}  at {now.strftime('%H:%M:%S')}")
                    except mysql.connector.errors.IntegrityError:
                        marked_today.add(label)
                label_text = f"{name} ({confidence:.0f}%)"
            else:
                color      = (0, 0, 255)
                label_text = "Unknown"

            cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
            cv2.putText(frame, label_text, (x, y-10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)

        cv2.putText(frame, f"Marked: {len(marked_today)} | Press Q to stop & export",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
        cv2.imshow("Smart Face Attendance — press Q to quit", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    cur.close()
    conn.close()
    print(f"\n✅  Session ended. {len(marked_today)} student(s) marked present.")

    # ── Auto export to Excel ──
    print("\n📊  Exporting attendance to Excel…")
    path = export_attendance_to_excel(today_date, auto=True)
    if path:
        print(f"✅  Excel file ready: {path}")
        print(f"    Open the '{EXCEL_DIR}' folder to find your sheet.")


# ══════════════════════════════════════════
#  4. VIEW ATTENDANCE REPORT (terminal)
# ══════════════════════════════════════════
def view_attendance():
    date_input = input("Enter date (YYYY-MM-DD) or press Enter for today: ").strip()
    date = date_input if date_input else datetime.now().strftime("%Y-%m-%d")

    conn = get_connection()
    cur  = conn.cursor()
    cur.execute("""
        SELECT s.name, s.roll_no, a.time, a.status
        FROM attendance a
        JOIN students s ON a.student_id = s.id
        WHERE a.date = %s
        ORDER BY a.time
    """, (date,))
    rows = cur.fetchall()
    cur.close()
    conn.close()

    print(f"\n{'─'*55}")
    print(f"  Attendance Report — {date}")
    print(f"{'─'*55}")
    if not rows:
        print("  No attendance records found for this date.")
    else:
        print(f"  {'Name':<20} {'Roll No':<12} {'Time':<10} Status")
        print(f"  {'─'*18} {'─'*10} {'─'*8} {'─'*8}")
        for name, roll, time, status in rows:
            print(f"  {name:<20} {roll:<12} {str(time):<10} {status}")
    print(f"{'─'*55}\n")


# ══════════════════════════════════════════
#  5. EXPORT EXCEL (manual, any date)
# ══════════════════════════════════════════
def manual_export_excel():
    date_input = input("Enter date to export (YYYY-MM-DD) or press Enter for today: ").strip()
    date = date_input if date_input else datetime.now().strftime("%Y-%m-%d")
    path = export_attendance_to_excel(date)
    if path:
        print(f"\n✅  Done! Open this file: {os.path.abspath(path)}")


# ══════════════════════════════════════════
#  MAIN MENU
# ══════════════════════════════════════════
def main():
    init_db()
    while True:
        print("\n╔══════════════════════════════════════════╗")
        print("║   Smart Face Attendance System           ║")
        print("╠══════════════════════════════════════════╣")
        print("║  1. Register New Student                 ║")
        print("║  2. Train Model                          ║")
        print("║  3. Mark Attendance (Camera + Excel)     ║")
        print("║  4. View Attendance Report (Terminal)    ║")
        print("║  5. Export Attendance to Excel (Manual)  ║")
        print("║  6. Exit                                 ║")
        print("╚══════════════════════════════════════════╝")

        choice = input("Enter choice (1-6): ").strip()
        if   choice == "1": register_student()
        elif choice == "2": train_model()
        elif choice == "3": mark_attendance()
        elif choice == "4": view_attendance()
        elif choice == "5": manual_export_excel()
        elif choice == "6": print("Goodbye! 👋"); sys.exit(0)
        else: print("⚠️  Invalid choice. Enter 1-6.")


if __name__ == "__main__":
    main()
