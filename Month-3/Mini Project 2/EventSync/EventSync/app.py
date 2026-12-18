
import os
import secrets
from datetime import datetime, timedelta
from functools import wraps

from flask import (
    Flask, render_template, request, jsonify,
    redirect, url_for, session, abort
)
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from database.db import get_db_connection


# ==================================================
# FLASK CONFIGURATION
# ==================================================

app = Flask(__name__)

app.secret_key = os.environ.get("FLASK_SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("FLASK_SECRET_KEY is missing!")


# ==================================================
# ROLE-BASED ACCESS CONTROL
# ==================================================

def role_required(*allowed_roles):
    def decorator(view_function):
        @wraps(view_function)
        def wrapper(*args, **kwargs):

            if "user_id" not in session:
                return redirect(url_for("login"))

            if session.get("role") not in allowed_roles:
                abort(403)

            return view_function(*args, **kwargs)

        return wrapper
    return decorator


# ==================================================
# AUDIT LOGGING
# ==================================================

def record_audit(
    conn,
    action,
    entity_type,
    entity_id=None,
    result="SUCCESS",
    old_value=None,
    new_value=None
):
    conn.execute("""
        INSERT INTO Audit_Entry (
            actor_id, action, entity_type, entity_id,
            old_value, new_value, result
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        session.get("user_id"),
        action,
        entity_type,
        entity_id,
        old_value,
        new_value,
        result
    ))


# ==================================================
# HOME
# ==================================================

@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    return redirect(url_for("login"))


# ==================================================
# DATABASE TEST
# ==================================================

@app.route("/db-test")
def database_test():
    conn = get_db_connection()

    try:
        conn.execute("SELECT 1").fetchone()
        return "EventSync database connected successfully!"
    finally:
        conn.close()


# ==================================================
# PARTICIPANT REGISTRATION
# ==================================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            return render_template(
                "register.html",
                message="Please fill in all fields."
            )

        conn = get_db_connection()

        try:
            existing_user = conn.execute(
                "SELECT user_id FROM User WHERE email = ?",
                (email,)
            ).fetchone()

            if existing_user:
                return render_template(
                    "register.html",
                    message="This email is already registered."
                )

            password_hash = generate_password_hash(password)

            conn.execute("""
                INSERT INTO User (name, email, password_hash, role)
                VALUES (?, ?, ?, 'PARTICIPANT')
            """, (name, email, password_hash))

            conn.commit()

            return redirect(url_for("login"))

        finally:
            conn.close()

    return render_template("register.html")


# ==================================================
# LOGIN
# ==================================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db_connection()

        try:
            user = conn.execute("""
                SELECT user_id, name, email, password_hash, role
                FROM User
                WHERE email = ?
            """, (email,)).fetchone()
        finally:
            conn.close()

        if user and check_password_hash(
            user["password_hash"], password
        ):

            session.clear()

            session["user_id"] = user["user_id"]
            session["name"] = user["name"]
            session["email"] = user["email"]
            session["role"] = user["role"]

            return redirect(url_for("dashboard"))

        return render_template(
            "login.html",
            message="Invalid email or password."
        )

    return render_template("login.html")


# ==================================================
# DASHBOARD
# ==================================================

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template(
        "dashboard.html",
        name=session.get("name", "Participant"),
        role=session.get("role", "PARTICIPANT")
    )


# ==================================================
# EXPLORE EVENTS
# ==================================================

@app.route("/explore-events")
@role_required("PARTICIPANT")
def explore_events():

    conn = get_db_connection()

    try:
        events = conn.execute("""
            SELECT
                Event.event_id,
                Event.title,
                Event.description,
                Event.event_date,
                Event.location,
                COUNT(Session.session_id) AS session_count
            FROM Event
            LEFT JOIN Session
                ON Event.event_id = Session.event_id
            GROUP BY Event.event_id
            ORDER BY Event.event_date ASC
        """).fetchall()

    finally:
        conn.close()

    return render_template(
        "explore_events.html",
        events=events
    )


# ==================================================
# VIEW EVENT SESSIONS
# ==================================================

@app.route("/event/<int:event_id>/sessions")
@role_required("PARTICIPANT")
def view_event_sessions(event_id):

    conn = get_db_connection()

    try:
        event = conn.execute("""
            SELECT *
            FROM Event
            WHERE event_id = ?
        """, (event_id,)).fetchone()

        if not event:
            abort(404)

        sessions = conn.execute("""
            SELECT
                Session.*,
                Session.capacity - (
                    SELECT COUNT(*)
                    FROM Registration
                    WHERE Registration.session_id = Session.session_id
                    AND Registration.status = 'REGISTERED'
                ) AS available_seats
            FROM Session
            WHERE Session.event_id = ?
            ORDER BY Session.start_time ASC
        """, (event_id,)).fetchall()

    finally:
        conn.close()

    return render_template(
        "event_sessions.html",
        event=event,
        sessions=sessions,
        message=request.args.get("message", "")
    )


# ==================================================
# REGISTER FOR A SESSION
# ==================================================

@app.route("/register-session/<int:session_id>", methods=["POST"])
@role_required("PARTICIPANT")
def register_session(session_id):

    participant_id = session.get("user_id")
    conn = get_db_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        selected_session = conn.execute("""
            SELECT session_id, event_id, capacity
            FROM Session
            WHERE session_id = ?
        """, (session_id,)).fetchone()

        if not selected_session:
            conn.rollback()
            abort(404)

        existing_registration = conn.execute("""
            SELECT registration_id, status
            FROM Registration
            WHERE participant_id = ?
            AND session_id = ?
        """, (participant_id, session_id)).fetchone()

        if existing_registration:
            if existing_registration["status"] == "REGISTERED":
                conn.rollback()

                return redirect(url_for(
                    "view_event_sessions",
                    event_id=selected_session["event_id"],
                    message="You are already registered for this session."
                ))

        registered_count = conn.execute("""
            SELECT COUNT(*) AS total
            FROM Registration
            WHERE session_id = ?
            AND status = 'REGISTERED'
        """, (session_id,)).fetchone()["total"]

        if registered_count >= selected_session["capacity"]:
            conn.rollback()

            return redirect(url_for(
                "view_event_sessions",
                event_id=selected_session["event_id"],
                message="Sorry! This session is full."
            ))

        if existing_registration:
            conn.execute("""
                UPDATE Registration
                SET status = 'REGISTERED',
                    registered_at = CURRENT_TIMESTAMP
                WHERE registration_id = ?
            """, (existing_registration["registration_id"],))
        else:
            cursor = conn.execute("""
                INSERT INTO Registration
                    (participant_id, session_id, status)
                VALUES (?, ?, 'REGISTERED')
            """, (participant_id, session_id))

            registration_id = cursor.lastrowid

        record_audit(
            conn,
            "SESSION_REGISTRATION",
            "Registration",
            existing_registration["registration_id"]
            if existing_registration else registration_id,
            new_value="REGISTERED"
        )

        conn.commit()

        return redirect(url_for(
            "view_event_sessions",
            event_id=selected_session["event_id"],
            message="Registration successful! Your seat is confirmed."
        ))

    except Exception:
        conn.rollback()
        app.logger.exception("Session registration failed.")
        return "Registration failed. Please check server logs.", 500

    finally:
        conn.close()


# ==================================================
# MY REGISTRATIONS
# ==================================================

@app.route("/my-registrations")
@role_required("PARTICIPANT")
def my_registrations():

    participant_id = session.get("user_id")
    conn = get_db_connection()

    try:
        registrations = conn.execute("""
            SELECT
                Session.session_id,
                Registration.registered_at,
                Registration.status,
                Session.session_name,
                Session.start_time,
                Session.end_time,
                Event.title AS event_title,
                Event.event_date,
                Event.location
            FROM Registration
            JOIN Session
                ON Registration.session_id = Session.session_id
            JOIN Event
                ON Session.event_id = Event.event_id
            WHERE Registration.participant_id = ?
            ORDER BY Registration.registered_at DESC
        """, (participant_id,)).fetchall()

    finally:
        conn.close()

    return render_template(
        "my_registrations.html",
        registrations=registrations
    )

# ==================================================
# GENERATE PARTICIPANT CHECK-IN CODE
# ==================================================

@app.route("/generate-code/<int:session_id>", methods=["POST"])
@role_required("PARTICIPANT")
def generate_participant_code(session_id):

    participant_id = session.get("user_id")
    conn = get_db_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        registration = conn.execute("""
            SELECT Registration.registration_id,
                   Session.session_name,
                   Event.title AS event_title
            FROM Registration
            JOIN Session
                ON Registration.session_id = Session.session_id
            JOIN Event
                ON Session.event_id = Event.event_id
            WHERE Registration.participant_id = ?
              AND Registration.session_id = ?
              AND Registration.status = 'REGISTERED'
        """, (participant_id, session_id)).fetchone()

        if not registration:
            conn.rollback()
            return "Active registration not found.", 404

        existing_checkin = conn.execute("""
            SELECT checkin_id
            FROM Checkin
            WHERE participant_id = ?
              AND session_id = ?
        """, (participant_id, session_id)).fetchone()

        if existing_checkin:
            conn.rollback()
            return "You have already checked in for this session.", 400

        conn.execute("""
            UPDATE Participant_Code
            SET is_revoked = 1
            WHERE participant_id = ?
              AND session_id = ?
        """, (participant_id, session_id))

        code = None

        while True:
            candidate = str(secrets.randbelow(900000) + 100000)

            exists = conn.execute("""
                SELECT code_id
                FROM Participant_Code
                WHERE code = ?
            """, (candidate,)).fetchone()

            if not exists:
                code = candidate
                break

        expires_at = (
            datetime.now() + timedelta(minutes=5)
        ).strftime("%Y-%m-%d %H:%M:%S")

        conn.execute("""
            INSERT INTO Participant_Code
            (participant_id, session_id, code, expires_at, is_revoked)
            VALUES (?, ?, ?, ?, 0)
        """, (participant_id, session_id, code, expires_at))

        conn.commit()

        return render_template(
            "participant_code.html",
            code=code,
            event_title=registration["event_title"],
            session_name=registration["session_name"],
            expires_at=expires_at
        )

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()




# ==================================================
# CHECKER - VERIFY PARTICIPANT CODE
# ==================================================

@app.route("/checker/check-in", methods=["GET", "POST"])
@role_required("CHECKER")
def checker_checkin():

    if request.method == "GET":
        return render_template(
            "checker_checkin.html",
            message="",
            success=False
        )

    code = request.form.get("code", "").strip()

    conn = get_db_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        if not code or len(code) != 6 or not code.isdigit():

            record_audit(
                conn,
                "CHECKIN_ATTEMPT",
                "Checkin",
                None,
                result="FAILED",
                new_value="Invalid code format"
            )

            conn.commit()

            return render_template(
                "checker_checkin.html",
                message="Please enter a valid six-digit code.",
                success=False
            )

        code_record = conn.execute("""
            SELECT
                Participant_Code.code_id,
                Participant_Code.participant_id,
                Participant_Code.session_id,
                Participant_Code.expires_at,
                Participant_Code.is_revoked,
                User.name AS participant_name,
                Session.session_name,
                Event.title AS event_title
            FROM Participant_Code
            JOIN User
                ON Participant_Code.participant_id = User.user_id
            JOIN Session
                ON Participant_Code.session_id = Session.session_id
            JOIN Event
                ON Session.event_id = Event.event_id
            WHERE Participant_Code.code = ?
        """, (code,)).fetchone()

        if not code_record:

            record_audit(
                conn,
                "CHECKIN_ATTEMPT",
                "Checkin",
                None,
                result="FAILED",
                new_value="Unknown code"
            )

            conn.commit()

            return render_template(
                "checker_checkin.html",
                message="Invalid check-in code.",
                success=False
            )

        participant_id = code_record["participant_id"]
        session_id = code_record["session_id"]

        existing_checkin = conn.execute("""
            SELECT checkin_id
            FROM Checkin
            WHERE participant_id = ?
            AND session_id = ?
        """, (participant_id, session_id)).fetchone()

        if existing_checkin:

            record_audit(
                conn,
                "CHECKIN_ATTEMPT",
                "Checkin",
                existing_checkin["checkin_id"],
                result="FAILED",
                new_value="Duplicate check-in attempt"
            )

            conn.commit()

            return render_template(
                "checker_checkin.html",
                message="This participant has already checked in.",
                success=False
            )

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if code_record["is_revoked"] == 1 or code_record["expires_at"] <= now:

            record_audit(
                conn,
                "CHECKIN_ATTEMPT",
                "Checkin",
                code_record["code_id"],
                result="FAILED",
                new_value="Expired or revoked code"
            )

            conn.commit()

            return render_template(
                "checker_checkin.html",
                message="This code has expired or been revoked. Ask the participant to generate a new code.",
                success=False
            )

        registration = conn.execute("""
            SELECT status
            FROM Registration
            WHERE participant_id = ?
            AND session_id = ?
        """, (participant_id, session_id)).fetchone()

        if not registration or registration["status"] != "REGISTERED":

            record_audit(
                conn,
                "CHECKIN_ATTEMPT",
                "Checkin",
                code_record["code_id"],
                result="FAILED",
                new_value="No active registration"
            )

            conn.commit()

            return render_template(
                "checker_checkin.html",
                message="Participant does not have an active registration.",
                success=False
            )

        cursor = conn.execute("""
            INSERT INTO Checkin (
                participant_id,
                session_id,
                checked_in_by,
                code_id
            )
            VALUES (?, ?, ?, ?)
        """, (
            participant_id,
            session_id,
            session.get("user_id"),
            code_record["code_id"]
        ))

        checkin_id = cursor.lastrowid

        conn.execute("""
            UPDATE Participant_Code
            SET is_revoked = 1
            WHERE code_id = ?
        """, (code_record["code_id"],))

        record_audit(
            conn,
            "CHECKIN_SUCCESS",
            "Checkin",
            checkin_id,
            result="SUCCESS",
            new_value=code_record["participant_name"]
        )

        conn.commit()

        return render_template(
            "checker_checkin.html",
            message=(
                "Check-in successful! "
                + code_record["participant_name"]
                + " has been marked present."
            ),
            success=True
        )

    except Exception:
        conn.rollback()
        app.logger.exception("Checker check-in failed.")
        return "Check-in failed. Please check server logs.", 500

    finally:
        conn.close()


# ==================================================
# ORGANIZER - EVENT MANAGEMENT
# ==================================================

@app.route("/organizer/events", methods=["GET", "POST"])
@role_required("ORGANIZER")
def organizer_events():

    conn = get_db_connection()

    try:
        if request.method == "POST":

            title = request.form.get("title", "").strip()
            description = request.form.get("description", "").strip()
            event_date = request.form.get("event_date", "").strip()
            location = request.form.get("location", "").strip()

            if not title or not event_date or not location:
                events = conn.execute("""
                    SELECT *
                    FROM Event
                    WHERE created_by = ?
                    ORDER BY event_id DESC
                """, (session["user_id"],)).fetchall()

                return render_template(
                    "organizer_events.html",
                    events=events,
                    message="Please fill in the required event details."
                )

            cursor = conn.execute("""
                INSERT INTO Event (
                    title, description, event_date,
                    location, created_by
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                title,
                description,
                event_date,
                location,
                session["user_id"]
            ))

            event_id = cursor.lastrowid

            record_audit(
                conn,
                "EVENT_CREATED",
                "Event",
                event_id,
                new_value=title
            )

            conn.commit()

        events = conn.execute("""
            SELECT *
            FROM Event
            WHERE created_by = ?
            ORDER BY event_id DESC
        """, (session["user_id"],)).fetchall()

    finally:
        conn.close()

    return render_template(
        "organizer_events.html",
        events=events
    )


# ==================================================
# ORGANIZER - SESSION MANAGEMENT
# ==================================================

@app.route(
    "/organizer/events/<int:event_id>/sessions",
    methods=["GET", "POST"]
)
@role_required("ORGANIZER")
def organizer_sessions(event_id):

    conn = get_db_connection()

    try:
        event = conn.execute("""
            SELECT *
            FROM Event
            WHERE event_id = ?
            AND created_by = ?
        """, (event_id, session["user_id"])).fetchone()

        if not event:
            abort(404)

        if request.method == "POST":

            session_name = request.form.get(
                "session_name", ""
            ).strip()

            start_time = request.form.get(
                "start_time", ""
            ).strip()

            end_time = request.form.get(
                "end_time", ""
            ).strip()

            capacity = request.form.get(
                "capacity", ""
            ).strip()

            if not session_name or not start_time or not end_time or not capacity:
                sessions = conn.execute("""
                    SELECT *
                    FROM Session
                    WHERE event_id = ?
                    ORDER BY start_time ASC
                """, (event_id,)).fetchall()

                return render_template(
                    "organizer_sessions.html",
                    event=event,
                    sessions=sessions,
                    message="Please fill in all session details."
                )

            try:
                capacity = int(capacity)

                if capacity <= 0:
                    raise ValueError

                if end_time <= start_time:
                    raise ValueError

            except ValueError:
                sessions = conn.execute("""
                    SELECT *
                    FROM Session
                    WHERE event_id = ?
                    ORDER BY start_time ASC
                """, (event_id,)).fetchall()

                return render_template(
                    "organizer_sessions.html",
                    event=event,
                    sessions=sessions,
                    message="Enter valid times and a positive capacity."
                )

            cursor = conn.execute("""
                INSERT INTO Session (
                    event_id, session_name,
                    start_time, end_time, capacity
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                event_id,
                session_name,
                start_time,
                end_time,
                capacity
            ))

            record_audit(
                conn,
                "SESSION_CREATED",
                "Session",
                cursor.lastrowid,
                new_value=session_name
            )

            conn.commit()

        sessions = conn.execute("""
            SELECT *
            FROM Session
            WHERE event_id = ?
            ORDER BY start_time ASC
        """, (event_id,)).fetchall()

    finally:
        conn.close()

    return render_template(
        "organizer_sessions.html",
        event=event,
        sessions=sessions
    )


# ==================================================
# CANCEL SESSION REGISTRATION
# ==================================================

@app.route("/cancel-registration/<int:session_id>", methods=["POST"])
@role_required("PARTICIPANT")
def cancel_registration(session_id):

    participant_id = session.get("user_id")
    conn = get_db_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        registration = conn.execute("""
            SELECT registration_id, status
            FROM Registration
            WHERE participant_id = ?
            AND session_id = ?
        """, (participant_id, session_id)).fetchone()

        if not registration:
            conn.rollback()
            return redirect(url_for("my_registrations"))

        if registration["status"] == "CANCELLED":
            conn.rollback()
            return redirect(url_for("my_registrations"))

        checkin = conn.execute("""
            SELECT checkin_id
            FROM Checkin
            WHERE participant_id = ?
            AND session_id = ?
        """, (participant_id, session_id)).fetchone()

        if checkin:
            conn.rollback()
            return redirect(url_for("my_registrations"))

        conn.execute("""
            UPDATE Registration
            SET status = 'CANCELLED'
            WHERE participant_id = ?
            AND session_id = ?
        """, (participant_id, session_id))

        conn.execute("""
            UPDATE Participant_Code
            SET is_revoked = 1
            WHERE participant_id = ?
            AND session_id = ?
        """, (participant_id, session_id))

        record_audit(
            conn,
            "REGISTRATION_CANCELLED",
            "Registration",
            registration["registration_id"],
            old_value="REGISTERED",
            new_value="CANCELLED"
        )

        conn.commit()

        return redirect(url_for("my_registrations"))

    except Exception:
        conn.rollback()
        app.logger.exception("Registration cancellation failed.")
        return "Cancellation failed. Please check server logs.", 500

    finally:
        conn.close()


# ==================================================
# ORGANIZER - LIVE ATTENDANCE DASHBOARD
# ==================================================

@app.route(
    "/organizer/attendance/<int:event_id>/<int:session_id>"
)
@role_required("ORGANIZER")
def organizer_attendance(event_id, session_id):

    conn = get_db_connection()

    try:
        event = conn.execute("""
            SELECT *
            FROM Event
            WHERE event_id = ?
            AND created_by = ?
        """, (event_id, session["user_id"])).fetchone()

        if not event:
            abort(404)

        selected_session = conn.execute("""
            SELECT *
            FROM Session
            WHERE session_id = ?
            AND event_id = ?
        """, (session_id, event_id)).fetchone()

        if not selected_session:
            abort(404)

        stats = conn.execute("""
            SELECT
                COUNT(Registration.registration_id) AS total_registered,
                COUNT(Checkin.checkin_id) AS checked_in
            FROM Registration
            LEFT JOIN Checkin
                ON Registration.participant_id = Checkin.participant_id
                AND Registration.session_id = Checkin.session_id
            WHERE Registration.session_id = ?
            AND Registration.status = 'REGISTERED'
        """, (session_id,)).fetchone()

        total_registered = stats["total_registered"]
        checked_in = stats["checked_in"]
        pending = total_registered - checked_in

        percentage = (
            round((checked_in / total_registered) * 100, 1)
            if total_registered else 0
        )

        participants = conn.execute("""
            SELECT
                User.name,
                User.email,
                Registration.registered_at,
                Checkin.checkin_time
            FROM Registration
            JOIN User
                ON Registration.participant_id = User.user_id
            LEFT JOIN Checkin
                ON Registration.participant_id = Checkin.participant_id
                AND Registration.session_id = Checkin.session_id
            WHERE Registration.session_id = ?
            AND Registration.status = 'REGISTERED'
            ORDER BY User.name ASC
        """, (session_id,)).fetchall()

    finally:
        conn.close()

    return render_template(
        "organizer_attendance.html",
        event=event,
        selected_session=selected_session,
        stats={
            "total_registered": total_registered,
            "checked_in": checked_in,
            "pending": pending
        },
        percentage=percentage,
        participants=participants
    )


# ==================================================
# ==================================================
# ORGANIZER - LIVE ATTENDANCE API
# ==================================================

@app.route("/api/organizer/attendance/<int:event_id>/<int:session_id>")
@role_required("ORGANIZER")
def live_attendance_api(event_id, session_id):

    conn = get_db_connection()

    try:
        event = conn.execute("""
            SELECT event_id
            FROM Event
            WHERE event_id = ?
            AND created_by = ?
        """, (event_id, session["user_id"])).fetchone()

        if not event:
            abort(404)

        selected_session = conn.execute("""
            SELECT session_id
            FROM Session
            WHERE session_id = ?
            AND event_id = ?
        """, (session_id, event_id)).fetchone()

        if not selected_session:
            abort(404)

        stats = conn.execute("""
            SELECT
                COUNT(Registration.registration_id) AS total_registered,
                COUNT(Checkin.checkin_id) AS checked_in
            FROM Registration
            LEFT JOIN Checkin
                ON Registration.participant_id = Checkin.participant_id
                AND Registration.session_id = Checkin.session_id
            WHERE Registration.session_id = ?
            AND Registration.status = 'REGISTERED'
        """, (session_id,)).fetchone()

        total = stats["total_registered"]
        checked = stats["checked_in"]

        participants = conn.execute("""
            SELECT
                User.name,
                User.email,
                Registration.registered_at,
                Checkin.checkin_time
            FROM Registration
            JOIN User
                ON Registration.participant_id = User.user_id
            LEFT JOIN Checkin
                ON Registration.participant_id = Checkin.participant_id
                AND Registration.session_id = Checkin.session_id
            WHERE Registration.session_id = ?
            AND Registration.status = 'REGISTERED'
            ORDER BY User.name ASC
        """, (session_id,)).fetchall()

        return jsonify({
            "success": True,
            "stats": {
                "total_registered": total,
                "checked_in": checked,
                "pending": total - checked,
                "percentage": round((checked / total) * 100, 1) if total else 0
            },
            "participants": [
                {
                    "name": person["name"],
                    "email": person["email"],
                    "registered_at": person["registered_at"],
                    "checkin_time": person["checkin_time"]
                }
                for person in participants
            ]
        })

    finally:
        conn.close()

# ORGANIZER - AUDIT HISTORY
# ==================================================

@app.route("/organizer/audit")
@role_required("ORGANIZER")
def organizer_audit():

    conn = get_db_connection()

    try:
        audit_entries = conn.execute("""
            SELECT
                Audit_Entry.audit_id,
                Audit_Entry.action,
                Audit_Entry.entity_type,
                Audit_Entry.entity_id,
                Audit_Entry.result,
                Audit_Entry.created_at,
                User.name AS actor_name
            FROM Audit_Entry
            LEFT JOIN User
                ON Audit_Entry.actor_id = User.user_id
            ORDER BY Audit_Entry.created_at DESC,
                     Audit_Entry.audit_id DESC
        """).fetchall()

    finally:
        conn.close()

    return render_template(
        "organizer_audit.html",
        audit_entries=audit_entries
    )


# ==================================================
# LOGOUT
# ==================================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# ==================================================
# RUN APPLICATION
# ==================================================

if __name__ == "__main__":
    app.run(debug=True)


