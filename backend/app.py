from flask import Flask, request
import os
from dotenv import load_dotenv
import os
from flask_cors import CORS
import requests

from auth import authenticate, hash_password, issue_token, role_required
from database import execute, fetch_all, fetch_one
from feedback import generate_feedback
from gpa_calculator import calculate_sgpa
from parser import parse_marks
import requests

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": ["http://localhost:3000", "http://localhost:3001", "http://localhost:3002"]}}, supports_credentials=True)

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '.env'))
CORS(app, resources={r"/*": {"origins": ["http://localhost:3000", "http://localhost:3001", "http://localhost:3002"]}}, supports_credentials=True)


def _mentor_id_for_user(user_id):
	record = fetch_one("SELECT mentor_id FROM mentors WHERE user_id = %s", (user_id,))
	return record["mentor_id"] if record else None


def _student_id_for_user(user_id):
	record = fetch_one(
		"SELECT student_id FROM students WHERE user_id = %s",
		(user_id,),
	)
	return record["student_id"] if record else None


def _student_id_for_parent(user_id):
	record = fetch_one(
		"SELECT student_id FROM parents WHERE user_id = %s",
		(user_id,),
	)
	return record["student_id"] if record else None


@app.route("/login", methods=["POST"])
def login():
	data = request.get_json(silent=True) or {}
	username = (data.get("username") or "").strip()
	password = data.get("password") or ""

	if not username or not password:
		return {"error": "Username and password required"}, 400

	user = authenticate(username, password)
	if not user:
		return {"error": "Invalid credentials"}, 401

	token = issue_token(user)
	return {
		"user_id": user["user_id"],
		"role": user["role"],
		"token": token,
	}


@app.route("/bootstrap-admin", methods=["POST"])
def bootstrap_admin():
	existing_admin = fetch_one("SELECT user_id FROM users WHERE role = 'admin' LIMIT 1")
	if existing_admin:
		return {"error": "Admin already exists"}, 400

	data = request.get_json(silent=True) or {}
	username = (data.get("username") or "").strip()
	password = data.get("password") or ""
	if not username or not password:
		return {"error": "Username and password required"}, 400

	user_row = execute(
		"INSERT INTO users (username, password_hash, role) VALUES (%s, %s, 'admin') RETURNING user_id",
		(username, hash_password(password)),
	)
	return {"status": "created", "user_id": user_row["user_id"]}


@app.route("/process", methods=["POST"])
@role_required("mentor")
def process_marks(user):
	import traceback
	try:
		api_key = os.environ.get("SPEECH_TO_TEXT_API_KEY")
		if not api_key:
			raise RuntimeError("SPEECH_TO_TEXT_API_KEY environment variable not set.")
		audio_path = "audio/input.wav"
		# 1. Upload audio file to AssemblyAI
		with open(audio_path, "rb") as f:
			upload_response = requests.post(
				"https://api.assemblyai.com/v2/upload",
				headers={"authorization": api_key},
				data=f
			)
		upload_response.raise_for_status()
		audio_url = upload_response.json()["upload_url"]

		# 2. Start transcription job
		transcript_response = requests.post(
			"https://api.assemblyai.com/v2/transcript",
			headers={"authorization": api_key, "content-type": "application/json"},
			json={"audio_url": audio_url}
		)
		transcript_response.raise_for_status()
		transcript_id = transcript_response.json()["id"]

		# 3. Poll for completion
		import time
		status = "queued"
		while status not in ("completed", "failed"):
			poll_response = requests.get(
				f"https://api.assemblyai.com/v2/transcript/{transcript_id}",
				headers={"authorization": api_key}
			)
			poll_response.raise_for_status()
			status = poll_response.json()["status"]
			if status == "completed":
				text = poll_response.json()["text"]
				break
			elif status == "failed":
				raise RuntimeError("AssemblyAI transcription failed: " + poll_response.json().get("error", "Unknown error"))
			time.sleep(2)

		data = parse_marks(text)
		sgpa = calculate_sgpa(data["marks"])
		feedback = generate_feedback(sgpa)
		return {
			"roll_no": data["roll_no"],
			"sgpa": sgpa,
			"feedback": feedback,
		}
	except Exception as exc:
		tb = traceback.format_exc()
		print("[ERROR in /process]", tb)
		return {"error": str(exc), "trace": tb}, 500


@app.route("/realtime/token", methods=["GET"])
def realtime_token():
	api_key = os.environ.get("SPEECH_TO_TEXT_API_KEY")
	if not api_key:
		return {"error": "SPEECH_TO_TEXT_API_KEY not set"}, 500
	try:
		resp = requests.post(
			"https://api.assemblyai.com/v2/realtime/token",
			headers={
				"authorization": api_key,
				"content-type": "application/json",
			},
		)
		if not resp.ok:
			return {"error": f"AssemblyAI token request failed: {resp.status_code}", "body": resp.text}, resp.status_code
		return resp.json()
	except Exception as exc:
		return {"error": str(exc)}, 500


@app.route("/admin/create-user", methods=["POST"])
@role_required("admin")
def create_user(user):
	data = request.get_json(silent=True) or {}
	username = (data.get("username") or "").strip()
	password = data.get("password") or ""
	role = data.get("role")

	if not username or not password or role not in {"admin", "mentor", "student", "parent"}:
		return {"error": "Invalid payload"}, 400

	user_row = execute(
		"INSERT INTO users (username, password_hash, role) VALUES (%s, %s, %s) RETURNING user_id",
		(username, hash_password(password), role),
	)
	user_id = user_row["user_id"]

	if role == "mentor":
		name = (data.get("name") or "").strip()
		if not name:
			return {"error": "Mentor name required"}, 400
		execute(
			"INSERT INTO mentors (name, user_id) VALUES (%s, %s)",
			(name, user_id),
		)
	elif role == "student":
		name = (data.get("name") or "").strip()
		roll_no = (data.get("roll_no") or "").strip()
		mentor_id = data.get("mentor_id")
		if not name or not roll_no:
			return {"error": "Student name and roll number required"}, 400
		execute(
			"INSERT INTO students (roll_no, name, mentor_id, user_id) VALUES (%s, %s, %s, %s)",
			(roll_no, name, mentor_id, user_id),
		)
	elif role == "parent":
		name = (data.get("name") or "").strip()
		student_id = data.get("student_id")
		if not name or not student_id:
			return {"error": "Parent name and student_id required"}, 400
		execute(
			"INSERT INTO parents (name, student_id, user_id) VALUES (%s, %s, %s)",
			(name, student_id, user_id),
		)

	return {"status": "created", "user_id": user_id}


@app.route("/admin/marks", methods=["GET"])
@role_required("admin")
def admin_marks(user):
	rows = fetch_all(
		"""
		SELECT marks.mark_id, students.roll_no, students.name, marks.subject, marks.marks,
			   marks.published, mentors.name AS mentor_name
		FROM marks
		JOIN students ON students.student_id = marks.student_id
		LEFT JOIN mentors ON mentors.mentor_id = marks.mentor_id
		ORDER BY marks.mark_id DESC
		"""
	)
	return {"marks": rows}


@app.route("/admin/mentors", methods=["GET"])
@role_required("admin")
def admin_mentors(user):
	rows = fetch_all(
		"""
		SELECT mentors.mentor_id, mentors.name, users.username
		FROM mentors
		JOIN users ON users.user_id = mentors.user_id
		ORDER BY mentors.mentor_id
		"""
	)
	return {"mentors": rows}


@app.route("/admin/students", methods=["GET"])
@role_required("admin")
def admin_students(user):
    # Dynamically fetch all subjects
    subject_rows = fetch_all("SELECT DISTINCT subject FROM marks ORDER BY subject")
    subjects = sorted(list(set([(row["subject"] or "").upper() for row in subject_rows])))
    if not subjects:
        subjects = ["maths", "physics", "chemistry"]  # fallback if no marks yet

    rows = fetch_all(
        """
        SELECT students.student_id, students.roll_no, students.name,
               mentors.name AS mentor_name, marks.subject, marks.marks, marks.semester
        FROM students
        LEFT JOIN mentors ON mentors.mentor_id = students.mentor_id
        LEFT JOIN marks ON marks.student_id = students.student_id
        ORDER BY students.student_id
        """
    )

    students = {}
    for row in rows:
        student_id = row["student_id"]
        if student_id not in students:
            students[student_id] = {
                "student_id": student_id,
                "roll_no": row["roll_no"],
                "name": row["name"],
                "mentor_name": row["mentor_name"],
                "marks": [], # Changed to list to support multiple semesters
            }
        
        if row["subject"]:
            students[student_id]["marks"].append({
                "subject": (row["subject"] or "").strip(),
                "marks": row["marks"],
                "semester": row["semester"] or 1
            })

    return {"subjects": subjects, "students": list(students.values())}


@app.route("/admin/students/list", methods=["GET"])
@role_required("admin")
def admin_students_list(user):
    rows = fetch_all(
        "SELECT student_id, roll_no, name FROM students ORDER BY student_id"
    )
    return {"students": rows}


@app.route("/mentor/marks", methods=["POST"])
@role_required("mentor")
def mentor_add_marks(user):
    data = request.get_json(silent=True) or {}
    student_id = data.get("student_id")
    subject = (data.get("subject") or "").strip()
    marks_value = data.get("marks")
    semester = data.get("semester")
    mentor_id = _mentor_id_for_user(user["user_id"])

    if not mentor_id:
        return {"error": "Mentor profile not found"}, 400
    if not student_id or not subject or marks_value is None:
        return {"error": "Invalid payload"}, 400
    
    # Default semester to 1 if not provided
    if not semester:
        semester = 1

    execute(
        "INSERT INTO marks (student_id, subject, marks, mentor_id, semester) VALUES (%s, %s, %s, %s, %s)",
        (student_id, subject, marks_value, mentor_id, semester),
    )
    return {"status": "saved"}


@app.route("/mentor/students", methods=["GET"])
@role_required("mentor")
def mentor_students(user):
    mentor_id = _mentor_id_for_user(user["user_id"])
    if not mentor_id:
        return {"error": "Mentor profile not found"}, 400

    # Removed "AND marks.mentor_id = %s" from LEFT JOIN.
    # This allows the mentor to see ALL marks for their assigned students,
    # even if those marks were added by a previous mentor.
    rows = fetch_all(
        """
        SELECT students.student_id, students.roll_no, students.name,
               marks.subject, marks.marks, marks.published, marks.semester
        FROM students
        LEFT JOIN marks
          ON marks.student_id = students.student_id
        WHERE students.mentor_id = %s
        ORDER BY students.student_id, marks.semester, marks.subject
        """,
        (mentor_id,),
    )

    students = {}
    for row in rows:
        student_id = row["student_id"]
        if student_id not in students:
            students[student_id] = {
                "student_id": student_id,
                "roll_no": row["roll_no"],
                "name": row["name"],
                "marks": [],
            }
        
        if row["subject"]:
            students[student_id]["marks"].append(
                {
                    "subject": row["subject"],
                    "marks": row["marks"],
                    "published": row["published"],
                    "semester": row["semester"] or 1,
                }
            )

    return {"students": list(students.values())}


@app.route("/mentor/marks/publish", methods=["POST"])
@role_required("mentor")
def mentor_publish_marks(user):
    data = request.get_json(silent=True) or {}
    student_id = data.get("student_id")
    mentor_id = _mentor_id_for_user(user["user_id"])
    if not mentor_id or not student_id:
        return {"error": "Invalid payload"}, 400

    execute(
        "UPDATE marks SET published = TRUE WHERE student_id = %s AND mentor_id = %s",
        (student_id, mentor_id),
    )
    return {"status": "published"}


@app.route("/mentor/announcements", methods=["POST"])
@role_required("mentor")
def mentor_announcement(user):
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    message = (data.get("message") or "").strip()
    target_role = data.get("target_role")
    mentor_id = _mentor_id_for_user(user["user_id"])

    if not mentor_id:
        return {"error": "Mentor profile not found"}, 400
    if not title or not message or target_role not in {"student", "parent", "both"}:
        return {"error": "Invalid payload"}, 400

    execute(
        "INSERT INTO announcements (mentor_id, title, message, target_role) VALUES (%s, %s, %s, %s)",
        (mentor_id, title, message, target_role),
    )
    return {"status": "created"}


@app.route("/student/marks", methods=["GET"])
@role_required("student")
def student_marks(user):
    student_id = _student_id_for_user(user["user_id"])
    if not student_id:
        return {"error": "Student profile not found"}, 400
    rows = fetch_all(
        "SELECT subject, marks, semester FROM marks WHERE student_id = %s AND published = TRUE ORDER BY semester, subject",
        (student_id,),
    )
    return {"marks": rows}


@app.route("/student/announcements", methods=["GET"])
@role_required("student")
def student_announcements(user):
    student_id = _student_id_for_user(user["user_id"])
    if not student_id:
        return {"error": "Student profile not found"}, 400

    # Filter announcements by the mentor assigned to this student
    rows = fetch_all(
        """
        SELECT title, message, created_at 
        FROM announcements 
        WHERE target_role IN ('student', 'both') 
        AND mentor_id = (SELECT mentor_id FROM students WHERE student_id = %s)
        ORDER BY created_at DESC
        """,
        (student_id,),
    )
    return {"announcements": rows}


@app.route("/parent/marks", methods=["GET"])
@role_required("parent")
def parent_marks(user):
    student_id = _student_id_for_parent(user["user_id"])
    if not student_id:
        return {"error": "Parent profile not found"}, 400
    rows = fetch_all(
        "SELECT subject, marks, semester FROM marks WHERE student_id = %s AND published = TRUE ORDER BY semester, subject",
        (student_id,),
    )
    return {"marks": rows}


@app.route("/parent/announcements", methods=["GET"])
@role_required("parent")
def parent_announcements(user):
    student_id = _student_id_for_parent(user["user_id"])
    if not student_id:
        return {"error": "Parent profile not found"}, 400

    # Filter announcements by the mentor assigned to the parent's child
    rows = fetch_all(
        """
        SELECT title, message, created_at 
        FROM announcements 
        WHERE target_role IN ('parent', 'both') 
        AND mentor_id = (SELECT mentor_id FROM students WHERE student_id = %s)
        ORDER BY created_at DESC
        """,
        (student_id,),
    )
    return {"announcements": rows}


if __name__ == "__main__":
    app.run(debug=True)
