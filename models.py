from datetime import datetime, timedelta
import sqlite3
import hashlib

DB_PATH = "thesaurus.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS admins (
        admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS books (
        book_id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        author TEXT NOT NULL,
        publisher TEXT,
        category TEXT,
        edition TEXT,
        total_copies INTEGER DEFAULT 1,
        available_copies INTEGER DEFAULT 1
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS students (
        student_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        department TEXT,
        year INTEGER,
        phone TEXT,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS book_issues (
        issue_id INTEGER PRIMARY KEY AUTOINCREMENT,
        book_id INTEGER NOT NULL,
        student_id INTEGER NOT NULL,
        issue_date TEXT NOT NULL,
        due_date TEXT NOT NULL,
        return_date TEXT,
        status TEXT DEFAULT 'issued',
        FOREIGN KEY (book_id) REFERENCES books(book_id),
        FOREIGN KEY (student_id) REFERENCES students(student_id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS fines (
        fine_id INTEGER PRIMARY KEY AUTOINCREMENT,
        issue_id INTEGER NOT NULL,
        amount REAL DEFAULT 0,
        days_late INTEGER DEFAULT 0,
        paid INTEGER DEFAULT 0,
        FOREIGN KEY (issue_id) REFERENCES book_issues(issue_id)
    )''')

    # Default admin
    hashed = hashlib.sha256("admin123".encode()).hexdigest()
    c.execute("INSERT OR IGNORE INTO admins (name, username, password) VALUES (?, ?, ?)",
              ("Administrator", "admin", hashed))

    conn.commit()
    conn.close()


# ─── Book Class ───────────────────────────────────────────────────────────────

class Book:
    FINE_RATE = 1.0  # per day

    def __init__(self, book_id, title, author, publisher, category, edition,
                 total_copies, available_copies):
        self.book_id = book_id
        self.title = title
        self.author = author
        self.publisher = publisher
        self.category = category
        self.edition = edition
        self.total_copies = total_copies
        self.available_copies = available_copies

    def is_available(self):
        return self.available_copies > 0

    def get_book_details(self):
        return {
            "book_id": self.book_id,
            "title": self.title,
            "author": self.author,
            "publisher": self.publisher,
            "category": self.category,
            "edition": self.edition,
            "total_copies": self.total_copies,
            "available_copies": self.available_copies,
            "is_available": self.is_available()
        }

    @staticmethod
    def add_book(title, author, publisher, category, edition, total_copies):
        conn = get_db()
        conn.execute(
            "INSERT INTO books (title, author, publisher, category, edition, total_copies, available_copies) VALUES (?,?,?,?,?,?,?)",
            (title, author, publisher, category, edition, total_copies, total_copies)
        )
        conn.commit()
        conn.close()

    @staticmethod
    def update_book(book_id, title, author, publisher, category, edition, total_copies):
        conn = get_db()
        conn.execute(
            "UPDATE books SET title=?, author=?, publisher=?, category=?, edition=?, total_copies=? WHERE book_id=?",
            (title, author, publisher, category, edition, total_copies, book_id)
        )
        conn.commit()
        conn.close()

    @staticmethod
    def delete_book(book_id):
        conn = get_db()
        conn.execute("DELETE FROM books WHERE book_id=?", (book_id,))
        conn.commit()
        conn.close()

    @staticmethod
    def search(query):
        conn = get_db()
        rows = conn.execute(
            "SELECT * FROM books WHERE title LIKE ? OR author LIKE ? OR category LIKE ?",
            (f"%{query}%", f"%{query}%", f"%{query}%")
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_all():
        conn = get_db()
        rows = conn.execute("SELECT * FROM books").fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_by_id(book_id):
        conn = get_db()
        row = conn.execute("SELECT * FROM books WHERE book_id=?", (book_id,)).fetchone()
        conn.close()
        return dict(row) if row else None


# ─── Student Class ─────────────────────────────────────────────────────────────

class Student:
    def __init__(self, student_id, name, department, year, phone, email):
        self.student_id = student_id
        self.name = name
        self.department = department
        self.year = year
        self.phone = phone
        self.email = email

    def request_book(self, book_id):
        return BookIssue.issue_book(book_id, self.student_id)

    def return_book(self, issue_id):
        return BookIssue.return_book(issue_id)

    @staticmethod
    def register(name, department, year, phone, email, password):
        hashed = hashlib.sha256(password.encode()).hexdigest()
        try:
            conn = get_db()
            conn.execute(
                "INSERT INTO students (name, department, year, phone, email, password) VALUES (?,?,?,?,?,?)",
                (name, department, year, phone, email, hashed)
            )
            conn.commit()
            conn.close()
            return True, "Registration successful"
        except sqlite3.IntegrityError:
            return False, "Email already registered"

    @staticmethod
    def login(email, password):
        hashed = hashlib.sha256(password.encode()).hexdigest()
        conn = get_db()
        row = conn.execute(
            "SELECT * FROM students WHERE email=? AND password=?", (email, hashed)
        ).fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def get_all():
        conn = get_db()
        rows = conn.execute("SELECT student_id, name, department, year, phone, email FROM students").fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_by_id(student_id):
        conn = get_db()
        row = conn.execute("SELECT student_id, name, department, year, phone, email FROM students WHERE student_id=?", (student_id,)).fetchone()
        conn.close()
        return dict(row) if row else None


# ─── Admin Class ───────────────────────────────────────────────────────────────

class Admin:
    def __init__(self, admin_id, name, username):
        self.admin_id = admin_id
        self.name = name
        self.username = username

    def add_book(self, title, author, publisher, category, edition, total_copies):
        Book.add_book(title, author, publisher, category, edition, total_copies)

    def issue_book(self, book_id, student_id):
        return BookIssue.issue_book(book_id, student_id)

    def accept_return(self, issue_id):
        return BookIssue.return_book(issue_id)

    @staticmethod
    def login(username, password):
        hashed = hashlib.sha256(password.encode()).hexdigest()
        conn = get_db()
        row = conn.execute(
            "SELECT * FROM admins WHERE username=? AND password=?", (username, hashed)
        ).fetchone()
        conn.close()
        return dict(row) if row else None


# ─── BookIssue Class ───────────────────────────────────────────────────────────

class BookIssue:
    DUE_DAYS = 14
    FINE_RATE = 1.0  # $1 per day late

    def __init__(self, issue_id, book_id, student_id, issue_date, due_date,
                 return_date, status):
        self.issue_id = issue_id
        self.book_id = book_id
        self.student_id = student_id
        self.issue_date = issue_date
        self.due_date = due_date
        self.return_date = return_date
        self.status = status

    def calculate_fine(self):
        if not self.return_date:
            check_date = datetime.now()
        else:
            check_date = datetime.strptime(self.return_date, "%Y-%m-%d")
        due = datetime.strptime(self.due_date, "%Y-%m-%d")
        days_late = (check_date - due).days
        if days_late > 0:
            return days_late, days_late * self.FINE_RATE
        return 0, 0.0

    @staticmethod
    def issue_book(book_id, student_id):
        conn = get_db()
        book = conn.execute("SELECT * FROM books WHERE book_id=?", (book_id,)).fetchone()
        if not book or book["available_copies"] < 1:
            conn.close()
            return False, "Book not available"

        # Check student doesn't already have this book
        existing = conn.execute(
            "SELECT * FROM book_issues WHERE book_id=? AND student_id=? AND status='issued'",
            (book_id, student_id)
        ).fetchone()
        if existing:
            conn.close()
            return False, "You already have this book issued"

        issue_date = datetime.now().strftime("%Y-%m-%d")
        due_date = (datetime.now() + timedelta(days=BookIssue.DUE_DAYS)).strftime("%Y-%m-%d")

        conn.execute(
            "INSERT INTO book_issues (book_id, student_id, issue_date, due_date, status) VALUES (?,?,?,?,?)",
            (book_id, student_id, issue_date, due_date, "issued")
        )
        conn.execute("UPDATE books SET available_copies = available_copies - 1 WHERE book_id=?", (book_id,))
        conn.commit()
        conn.close()
        return True, "Book issued successfully"

    @staticmethod
    def return_book(issue_id):
        conn = get_db()
        issue = conn.execute("SELECT * FROM book_issues WHERE issue_id=?", (issue_id,)).fetchone()
        if not issue or issue["status"] == "returned":
            conn.close()
            return False, "Invalid issue record"

        return_date = datetime.now().strftime("%Y-%m-%d")
        conn.execute(
            "UPDATE book_issues SET return_date=?, status='returned' WHERE issue_id=?",
            (return_date, issue_id)
        )
        conn.execute("UPDATE books SET available_copies = available_copies + 1 WHERE book_id=?", (issue["book_id"],))

        # Calculate and save fine if any
        due = datetime.strptime(issue["due_date"], "%Y-%m-%d")
        returned = datetime.strptime(return_date, "%Y-%m-%d")
        days_late = (returned - due).days
        if days_late > 0:
            amount = days_late * BookIssue.FINE_RATE
            conn.execute(
                "INSERT INTO fines (issue_id, amount, days_late) VALUES (?,?,?)",
                (issue_id, amount, days_late)
            )

        conn.commit()
        conn.close()
        return True, "Book returned successfully"

    @staticmethod
    def get_student_issues(student_id):
        conn = get_db()
        rows = conn.execute("""
            SELECT bi.*, b.title, b.author,
                   f.amount as fine_amount, f.days_late, f.paid
            FROM book_issues bi
            JOIN books b ON bi.book_id = b.book_id
            LEFT JOIN fines f ON bi.issue_id = f.issue_id
            WHERE bi.student_id=?
            ORDER BY bi.issue_date DESC
        """, (student_id,)).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_all_active():
        conn = get_db()
        rows = conn.execute("""
            SELECT bi.*, b.title, b.author, s.name as student_name, s.email
            FROM book_issues bi
            JOIN books b ON bi.book_id = b.book_id
            JOIN students s ON bi.student_id = s.student_id
            WHERE bi.status='issued'
            ORDER BY bi.due_date ASC
        """).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_all():
        conn = get_db()
        rows = conn.execute("""
            SELECT bi.*, b.title, b.author, s.name as student_name,
                   f.amount as fine_amount, f.paid
            FROM book_issues bi
            JOIN books b ON bi.book_id = b.book_id
            JOIN students s ON bi.student_id = s.student_id
            LEFT JOIN fines f ON bi.issue_id = f.issue_id
            ORDER BY bi.issue_date DESC
        """).fetchall()
        conn.close()
        return [dict(r) for r in rows]


# ─── Fine Class ────────────────────────────────────────────────────────────────

class Fine:
    def __init__(self, fine_id, issue_id, amount, days_late, paid):
        self.fine_id = fine_id
        self.issue_id = issue_id
        self.amount = amount
        self.days_late = days_late
        self.paid = paid

    def calculate_fine(self, days_late):
        self.days_late = days_late
        self.amount = days_late * BookIssue.FINE_RATE
        return self.amount

    def pay_fine(self):
        conn = get_db()
        conn.execute("UPDATE fines SET paid=1 WHERE fine_id=?", (self.fine_id,))
        conn.commit()
        conn.close()
        self.paid = 1

    @staticmethod
    def pay(fine_id):
        conn = get_db()
        conn.execute("UPDATE fines SET paid=1 WHERE fine_id=?", (fine_id,))
        conn.commit()
        conn.close()

    @staticmethod
    def get_all():
        conn = get_db()
        rows = conn.execute("""
            SELECT f.*, s.name as student_name, b.title as book_title, bi.due_date, bi.return_date
            FROM fines f
            JOIN book_issues bi ON f.issue_id = bi.issue_id
            JOIN students s ON bi.student_id = s.student_id
            JOIN books b ON bi.book_id = b.book_id
            ORDER BY f.paid ASC, f.amount DESC
        """).fetchall()
        conn.close()
        return [dict(r) for r in rows]
