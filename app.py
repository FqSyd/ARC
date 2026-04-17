import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
from supabase import create_client, Client
from dotenv import load_dotenv
import uuid

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "fallback-secret-key")

# Initialize Supabase
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")

if not url or not key or url == "YOUR_SUPABASE_URL":
    print("WARNING: Supabase URL and Key are not properly set in .env")
    supabase = None
else:
    try:
        supabase: Client = create_client(url, key)
    except Exception as e:
        print(f"Failed to initialize Supabase: {e}")
        supabase = None


# --- Middleware / Helpers ---
def login_required(f):
    def wrap(*args, **kwargs):
        if 'user_id' not in session:
            flash("You need to login first", "danger")
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    wrap.__name__ = f.__name__
    return wrap

# --- Routes ---

@app.route("/")
def index():
    return redirect(url_for('login'))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        phone = request.form.get("phone")
        password = request.form.get("password")

        if not all([name, email, password]):
            flash("Please fill out all required fields", "warning")
            return redirect(url_for('register'))

        try:
            # Check if email exists
            existing = supabase.table("users").select("*").eq("email", email).execute()
            if existing.data:
                flash("Email already registered", "danger")
                return redirect(url_for('register'))

            # Insert new user
            new_user = {
                "id": str(uuid.uuid4()),
                "name": name,
                "email": email,
                "phone": phone,
                "password": password  # Storing plaintext for simplicity as requested, hash in production!
            }
            res = supabase.table("users").insert(new_user).execute()
            
            flash("Registration successful! Please login.", "success")
            return redirect(url_for('login'))
            
        except Exception as e:
            flash(f"Error connecting to database: {e}", "danger")
            return redirect(url_for('register'))

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        try:
            res = supabase.table("users").select("*").eq("email", email).execute()
            if res.data and len(res.data) > 0:
                user = res.data[0]
                if user['password'] == password:
                    session['user_id'] = user['id']
                    session['user_name'] = user['name']
                    # Simple admin check logic
                    session['is_admin'] = (user['email'] == 'admin@crimereport.com')
                    
                    flash("Login successful", "success")
                    return redirect(url_for('dashboard'))
                else:
                    flash("Incorrect password", "danger")
            else:
                flash("Email not found", "danger")
        except Exception as e:
            flash(f"Database error: {e}", "danger")

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


@app.route("/dashboard")
def dashboard():
    # Guest and User dashboard area
    return render_template("dashboard.html")


@app.route("/report/new", methods=["GET", "POST"])
@login_required
def submit_report():
    if request.method == "POST":
        report_type = request.form.get("type")
        title = request.form.get("title")
        description = request.form.get("description")
        location = request.form.get("location")
        pincode = request.form.get("pincode")

        if not all([report_type, title, description, location, pincode]):
            flash("All fields are required.", "warning")
            return redirect(url_for('submit_report'))

        try:
            report_data = {
                "user_id": session['user_id'],
                "type": report_type,
                "title": title,
                "description": description,
                "location": location,
                "pincode": pincode,
                "status": "Pending"
            }
            supabase.table("reports").insert(report_data).execute()
            flash("Report submitted successfully.", "success")
            return redirect(url_for('track_reports'))
        except Exception as e:
            flash(f"Failed to submit report: {e}", "danger")

    return render_template("report.html")


@app.route("/track")
@login_required
def track_reports():
    try:
        user_id = session['user_id']
        res = supabase.table("reports").select("*").eq("user_id", user_id).execute()
        reports = res.data
    except Exception as e:
        flash(f"Error fetching reports: {e}", "danger")
        reports = []

    return render_template("track.html", reports=reports)


@app.route("/search", methods=["GET", "POST"])
def search():
    reports = None
    searched_pincode = None
    if request.method == "POST":
        pincode = request.form.get("pincode")
        if pincode:
            try:
                res = supabase.table("reports").select("*").eq("pincode", pincode).execute()
                reports = res.data
                searched_pincode = pincode
            except Exception as e:
                flash(f"Error searching database: {e}", "danger")
                
    return render_template("guest.html", reports=reports, searched_pincode=searched_pincode)


@app.route("/admin", methods=["GET", "POST"])
@login_required
def admin():
    if not session.get('is_admin'):
        flash("Unauthorized access. Admin privileges required.", "danger")
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        report_id = request.form.get("report_id")
        new_status = request.form.get("status")
        if report_id and new_status:
            try:
                supabase.table("reports").update({"status": new_status}).eq("id", report_id).execute()
                flash("Status updated successfully", "success")
            except Exception as e:
                flash(f"Failed to update status: {e}", "danger")
        return redirect(url_for('admin'))

    try:
        res = supabase.table("reports").select("*, users(name, phone)").execute()
        reports = res.data
    except Exception as e:
        flash(f"Error fetching admin reports: {e}", "danger")
        reports = []

    return render_template("admin.html", reports=reports)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
