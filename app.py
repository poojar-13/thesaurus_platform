from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from models import Book, Student, Admin, BookIssue, Fine, init_db
from functools import wraps

app = Flask(__name__)
app.secret_key = "thesaurus_secret_key_2024"

# ─── Auth Decorators ───────────────────────────────────────────────────────────

def student_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "student_id" not in session:
            return redirect(url_for("student_login"))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "admin_id" not in session:
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)
    return decorated

# ─── Home ──────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")

# ─── Student Auth ──────────────────────────────────────────────────────────────

@app.route("/student/register", methods=["GET", "POST"])
def student_register():
    if request.method == "POST":
        success, msg = Student.register(
            request.form["name"], request.form["department"],
            request.form["year"], request.form["phone"],
            request.form["email"], request.form["password"]
        )
        if success:
            flash(msg, "success")
            return redirect(url_for("student_login"))
        flash(msg, "error")
    return render_template("student_register.html")

@app.route("/student/login", methods=["GET", "POST"])
def student_login():
    if request.method == "POST":
        student = Student.login(request.form["email"], request.form["password"])
        if student:
            session["student_id"] = student["student_id"]
            session["student_name"] = student["name"]
            return redirect(url_for("student_dashboard"))
        flash("Invalid email or password", "error")
    return render_template("student_login.html")

@app.route("/student/logout")
def student_logout():
    session.pop("student_id", None)
    session.pop("student_name", None)
    return redirect(url_for("index"))

# ─── Student Dashboard ─────────────────────────────────────────────────────────

@app.route("/student/dashboard")
@student_required
def student_dashboard():
    issues = BookIssue.get_student_issues(session["student_id"])
    return render_template("student_dashboard.html", issues=issues)

@app.route("/student/books")
@student_required
def student_books():
    query = request.args.get("q", "")
    books = Book.search(query) if query else Book.get_all()
    return render_template("student_books.html", books=books, query=query)

@app.route("/student/borrow/<int:book_id>", methods=["POST"])
@student_required
def borrow_book(book_id):
    success, msg = BookIssue.issue_book(book_id, session["student_id"])
    flash(msg, "success" if success else "error")
    return redirect(url_for("student_books"))

@app.route("/student/return/<int:issue_id>", methods=["POST"])
@student_required
def return_book(issue_id):
    success, msg = BookIssue.return_book(issue_id)
    flash(msg, "success" if success else "error")
    return redirect(url_for("student_dashboard"))

@app.route("/student/pay_fine/<int:fine_id>", methods=["POST"])
@student_required
def pay_fine(fine_id):
    Fine.pay(fine_id)
    flash("Fine paid successfully", "success")
    return redirect(url_for("student_dashboard"))

# ─── Admin Auth ────────────────────────────────────────────────────────────────

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        admin = Admin.login(request.form["username"], request.form["password"])
        if admin:
            session["admin_id"] = admin["admin_id"]
            session["admin_name"] = admin["name"]
            return redirect(url_for("admin_dashboard"))
        flash("Invalid credentials", "error")
    return render_template("admin_login.html")

@app.route("/admin/logout")
def admin_logout():
    session.pop("admin_id", None)
    session.pop("admin_name", None)
    return redirect(url_for("index"))

# ─── Admin Dashboard ───────────────────────────────────────────────────────────

@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    books = Book.get_all()
    active_issues = BookIssue.get_all_active()
    all_issues = BookIssue.get_all()
    fines = Fine.get_all()
    students = Student.get_all()
    stats = {
        "total_books": len(books),
        "active_issues": len(active_issues),
        "total_students": len(students),
        "unpaid_fines": sum(f["amount"] for f in fines if not f["paid"])
    }
    return render_template("admin_dashboard.html",
                           books=books, active_issues=active_issues,
                           all_issues=all_issues, fines=fines,
                           students=students, stats=stats)

@app.route("/admin/books/add", methods=["GET", "POST"])
@admin_required
def admin_add_book():
    if request.method == "POST":
        Book.add_book(
            request.form["title"], request.form["author"],
            request.form["publisher"], request.form["category"],
            request.form["edition"], int(request.form["total_copies"])
        )
        flash("Book added successfully", "success")
        return redirect(url_for("admin_dashboard"))
    return render_template("admin_add_book.html")

@app.route("/admin/books/delete/<int:book_id>", methods=["POST"])
@admin_required
def admin_delete_book(book_id):
    Book.delete_book(book_id)
    flash("Book removed successfully", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/issue/<int:book_id>/<int:student_id>", methods=["POST"])
@admin_required
def admin_issue_book(book_id, student_id):
    success, msg = BookIssue.issue_book(book_id, student_id)
    flash(msg, "success" if success else "error")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/return/<int:issue_id>", methods=["POST"])
@admin_required
def admin_return_book(issue_id):
    success, msg = BookIssue.return_book(issue_id)
    flash(msg, "success" if success else "error")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/fines/pay/<int:fine_id>", methods=["POST"])
@admin_required
def admin_pay_fine(fine_id):
    Fine.pay(fine_id)
    flash("Fine marked as paid", "success")
    return redirect(url_for("admin_dashboard"))

# ─── Reports ───────────────────────────────────────────────────────────────────

@app.route("/admin/reports")
@admin_required
def admin_reports():
    all_issues = BookIssue.get_all()
    fines = Fine.get_all()
    issued = [i for i in all_issues if i["status"] == "issued"]
    returned = [i for i in all_issues if i["status"] == "returned"]
    return render_template("admin_reports.html",
                           issued=issued, returned=returned, fines=fines)

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
