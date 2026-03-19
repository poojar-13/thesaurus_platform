# Thesaurus Platform — Book Bank System

## Setup Instructions

### 1. Install Python
Make sure Python 3.8+ is installed on your computer.

### 2. Install dependencies
Open a terminal in this folder and run:
```
pip install flask
```

### 3. Run the app
```
python app.py
```

### 4. Open in browser
Go to: http://localhost:5000

---

## Default Login Credentials

**Admin/Staff:**
- Username: `admin`
- Password: `admin123`

**Students:** Register via the homepage

---

## Project Structure

```
thesaurus_platform/
├── app.py          # Flask routes (all API endpoints)
├── models.py       # OOP classes (Book, Student, Admin, BookIssue, Fine)
├── requirements.txt
└── templates/
    ├── base.html
    ├── index.html
    ├── student_login.html
    ├── student_register.html
    ├── student_dashboard.html
    ├── student_books.html
    ├── admin_login.html
    ├── admin_dashboard.html
    ├── admin_add_book.html
    └── admin_reports.html
```

## OOP Classes

| Class | Attributes | Methods |
|---|---|---|
| Book | book_id, title, author, publisher, category, edition, total_copies, available_copies | get_book_details(), add_book(), update_book(), search() |
| Student | student_id, name, department, year, phone, email | request_book(), return_book(), register(), login() |
| Admin | admin_id, name, username | add_book(), issue_book(), accept_return(), login() |
| BookIssue | issue_id, book_id, student_id, issue_date, due_date, return_date, status | issue_book(), return_book(), calculate_fine() |
| Fine | fine_id, issue_id, amount, days_late, paid | calculate_fine(), pay_fine() |

## Fine Policy
- Books are due 14 days after issue
- Fine rate: $1.00 per day late
