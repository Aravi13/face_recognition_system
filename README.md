# Smart Face Attendance System
### By Aravind Pandiyan | Python + OpenCV + MySQL

---

## 📁 Project Structure

```
face_attendance/
├── attendance.py       ← Main program
├── requirements.txt    ← Python packages
├── dataset/            ← Auto-created (stores face images)
└── trainer/            ← Auto-created (stores trained model)
```

---

## ✅ STEP-BY-STEP SETUP GUIDE

---

### STEP 1 — Install Python
- Download Python 3.10 or 3.11 from https://www.python.org/downloads/
- During install, ✅ check **"Add Python to PATH"**
- Verify: open Command Prompt → type `python --version`

---

### STEP 2 — Install MySQL
- Download MySQL Community Server from https://dev.mysql.com/downloads/mysql/
- Install it and set a **root password** (remember this!)
- Verify: open Command Prompt → type `mysql -u root -p`

---

### STEP 3 — Edit the DB password in the code
Open `attendance.py` and find this section near the top:

```python
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "your_password",   # ← CHANGE THIS
    "database": "face_attendance"
}
```

Replace `your_password` with your actual MySQL root password.

---

### STEP 4 — Install Python Libraries
Open Command Prompt inside the project folder and run:

```
pip install -r requirements.txt
```

> ⚠️ If you get an error about `opencv-contrib-python` conflicting with `opencv-python`,
> run this first: `pip uninstall opencv-python opencv-contrib-python -y`
> Then: `pip install opencv-contrib-python`

---

### STEP 5 — Run the Program

```
python attendance.py
```

You will see this menu:

```
╔══════════════════════════════════════╗
║   Smart Face Attendance System       ║
╠══════════════════════════════════════╣
║  1. Register New Student             ║
║  2. Train Model                      ║
║  3. Mark Attendance (Camera)         ║
║  4. View Attendance Report           ║
║  5. Exit                             ║
╚══════════════════════════════════════╝
```

---

## 🔄 HOW TO USE (Order matters!)

### 👤 Register Students First
1. Choose option **1**
2. Enter name and roll number
3. Your webcam will open — look at the camera
4. It will capture **50 face photos** automatically
5. Repeat for each student

### 🧠 Train the Model
1. After registering all students, choose option **2**
2. Wait for training to complete (takes 10–30 seconds)
3. ✅ You only need to do this once (or when you add new students)

### 📷 Mark Attendance
1. Choose option **3**
2. Webcam opens — students look at the camera
3. System recognizes each face and marks attendance in MySQL
4. Green box = recognized, Red box = unknown
5. Press **Q** to stop

### 📋 View Attendance Report
1. Choose option **4**
2. Enter a date (e.g., `2026-06-01`) or press Enter for today
3. See the full attendance list

---

## ⚠️ COMMON ERRORS & FIXES

| Error | Fix |
|-------|-----|
| `ModuleNotFoundError: cv2` | Run `pip install opencv-contrib-python` |
| `Access denied for user 'root'` | Wrong MySQL password in DB_CONFIG |
| `Trainer file not found` | Run option 2 (Train Model) before option 3 |
| Camera not opening | Check webcam is connected; try changing `cv2.VideoCapture(0)` to `cv2.VideoCapture(1)` |
| Low recognition accuracy | Register more face samples (retrain), ensure good lighting |

---

## 🛠️ TECHNOLOGIES USED
- **Python 3.10+** — Core programming language
- **OpenCV** — Face detection & recognition (LBPH algorithm)
- **MySQL** — Attendance data storage
- **mysql-connector-python** — Python-MySQL bridge
- **NumPy** — Image array processing

---

## 📌 DATABASE SCHEMA

```sql
-- Students table
CREATE TABLE students (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    name       VARCHAR(100),
    roll_no    VARCHAR(50) UNIQUE,
    created_at DATETIME
);

-- Attendance table
CREATE TABLE attendance (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT (FK → students.id),
    date       DATE,
    time       TIME,
    status     VARCHAR(20)
);
```
