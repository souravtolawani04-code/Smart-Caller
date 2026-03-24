
from flask import Flask, render_template, request, redirect,flash
import mysql.connector

app = Flask(__name__)
app.secret_key = "secret123"

# MySQL Connection
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Sourav2006",
    database="smartcaller"
)

cursor = db.cursor(buffered=True)


# HOME PAGE
@app.route("/")
def home():
    return render_template("index.html", result=None)


# VERIFY NUMBER
@app.route("/verify", methods=["POST"])
def verify():

    phone = request.form.get("phone")

    query = "SELECT name, location, risk, risk_width FROM callers WHERE phone=%s"
    cursor.execute(query, (phone,))
    data = cursor.fetchone()

    if data:
        result = {
            "phone": phone,
            "name": data[0],
            "location": data[1],
            "risk": data[2],
            "risk_width": data[3]
        }

    else:
        result = {
            "phone": phone,
            "name": "Unknown Caller",
            "location": "Unknown",
            "risk": "LOW RISK",
            "risk_width": "20%"
        }

    return render_template("index.html", result=result)


# REPORT SPAM
from flask import flash

@app.route("/report", methods=["POST"])
def report():

    phone = request.form.get("phone")

    # 🔍 check if exists in callers
    cursor.execute("SELECT name, location, risk FROM callers WHERE phone=%s", (phone,))
    data = cursor.fetchone()

    if data:
        name, location, old_risk = data
    else:
        name = "Unknown"
        location = "Unknown"
        old_risk = "LOW RISK"

    # 🔥 risk logic (same as yours)
    if old_risk == "LOW RISK":
        new_risk = "MEDIUM RISK"
        width = "55%"
    elif old_risk == "MEDIUM RISK":
        new_risk = "HIGH RISK"
        width = "85%"
    else:
        new_risk = "HIGH RISK"
        width = "85%"

    # ✅ UPDATE callers table
    cursor.execute("""
        UPDATE callers 
        SET risk=%s, risk_width=%s 
        WHERE phone=%s
    """, (new_risk, width, phone))

    cursor.execute("""
    INSERT INTO activity (action, phone)
    VALUES (%s, %s)
""", ("Reported Spam", phone))

    # 🔍 duplicate check in spam_reports
    cursor.execute("SELECT * FROM spam_reports WHERE phone=%s", (phone,))
    exist = cursor.fetchone()

    if exist:
        flash("⚠️ You already reported this number")   # ✅ ADD
    else:
        # ✅ INSERT into spam_reports
        cursor.execute("""
            INSERT INTO spam_reports (phone, name, location)
            VALUES (%s, %s, %s)
        """, (phone, name, location))

        flash("🚩 Reported successfully")  # ✅ ADD

    db.commit()

    return redirect("/")

# FEATURES PAGE
@app.route("/features")
def features():
    return render_template("features.html")


# PRIVACY PAGE
@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


# DASHBOARD PAGE
@app.route("/dashboard")
def dashboard():

    query = "SELECT phone,name,location FROM saved_numbers"
    cursor.execute(query)

    data = cursor.fetchall()

    return render_template("dashboard.html", numbers=data)


# PREMIUM PAGE
@app.route("/premium")
def premium():
    return render_template("premium.html")

from flask import flash

@app.route("/save", methods=["POST"])
def save():

    phone = request.form.get("phone")

    # Check already exists
    check = "SELECT * FROM saved_numbers WHERE phone=%s"
    cursor.execute(check, (phone,))
    exist = cursor.fetchone()

    if exist:
        flash("⚠️ Already saved this number")
        return redirect("/")

    # Insert
    query = "SELECT name, location FROM callers WHERE phone=%s"
    cursor.execute(query, (phone,))
    data = cursor.fetchone()

    name = data[0] if data else "Unknown"
    location = data[1] if data else "Unknown"

    insert = """
    INSERT INTO saved_numbers (phone, name, location)
    VALUES (%s, %s, %s)
    """
    cursor.execute(insert, (phone, name, location))
    db.commit()

    cursor.execute("""
    INSERT INTO activity (action, phone)
    VALUES (%s, %s)
""", ("Saved Number", phone))

    flash("Number saved successfully")
    return redirect("/")

@app.route("/saved_numbers")
def saved_numbers():

    query = "SELECT phone, name, location FROM saved_numbers"
    cursor.execute(query)

    numbers = cursor.fetchall()

    return render_template("saved_numbers.html", numbers=numbers)

@app.route("/security")
def security():
    return render_template("security.html")


@app.route("/selfservice")
def selfservice():
    return render_template("selfservice.html")


@app.route("/analytics")
def analytics():

    cursor.execute("SELECT COUNT(*) FROM callers")
    total = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM callers WHERE risk='HIGH RISK'")
    high = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM callers WHERE risk='MEDIUM RISK'")
    medium = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM callers WHERE risk='LOW RISK'")
    low = cursor.fetchone()[0]

    return render_template(
        "analytics.html",
        total=total,
        high=high,
        medium=medium,
        low=low
    )

@app.route("/spam_reports")
def spam_reports():

    cursor.execute("SELECT phone,name,location FROM spam_reports")
    reports = cursor.fetchall()

    return render_template("spam_reports.html", reports=reports)

@app.route("/profile", methods=["GET","POST"])
def profile():

    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        phone = request.form.get("phone")
        city = request.form.get("city")

        cursor.execute("""
            INSERT INTO user_profile (name,email,phone,city)
            VALUES (%s,%s,%s,%s)
        """, (name,email,phone,city))

        db.commit()

        flash("✅ Profile Saved")
        return redirect("/profile")

    return render_template("profile.html")

@app.route("/activity")
def activity():

    cursor.execute("SELECT action, phone, time FROM activity ORDER BY id DESC")
    activities = cursor.fetchall()

    return render_template("activity.html", activities=activities)

@app.route("/scams")
def scams():
    return render_template("scams.html")


@app.route("/scam/<type>")
def scam_detail(type):

    data = {
        "phishing": {
            "title": "🎣 Phishing Scam",
            "desc": "Fraudsters send fake links to steal your data.",
            "avoid": "Never click unknown links. Always verify URL."
        },
        "social": {
            "title": "🧠 Social Engineering",
            "desc": "Attackers manipulate you to reveal info.",
            "avoid": "Never share personal info on calls."
        },
        "otp": {
            "title": "📱 OTP Scam",
            "desc": "Scammers ask OTP to access your account.",
            "avoid": "Never share OTP with anyone."
        },
        "bank": {
            "title": "🏦 Bank Fraud",
            "desc": "Fake bank officials call you.",
            "avoid": "Bank never asks PIN or OTP."
        },
        "lottery": {
            "title": "🎁 Lottery Scam",
            "desc": "Fake prize winning messages.",
            "avoid": "Ignore unknown prize claims."
        },
        "fakecall": {
            "title": "📞 Fake Calls",
            "desc": "Unknown callers asking money.",
            "avoid": "Block and report such numbers."
        }
    }

    return render_template("scam_detail.html", scam=data[type])

if __name__ == "__main__":
    app.run(debug=True)