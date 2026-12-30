import json
import os
from werkzeug.security import generate_password_hash, check_password_hash

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'instance', 'users.json')
ADMIN_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'instance', 'admins.json')

def init_user_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    if not os.path.exists(DB_PATH):
        # Default demo student account
        default_users = {
            "student@solivana.edu": {
                "name": "Aarav Sharma",
                "email": "student@solivana.edu",
                "password_hash": generate_password_hash("password123", method="pbkdf2:sha256"),
                "student_id": "SOL-2026-4412",
                "department": "Computer Science & Engineering",
                "year": "3rd Year"
            }
        }
        with open(DB_PATH, 'w', encoding='utf-8') as f:
            json.dump(default_users, f, indent=2)

def load_users():
    init_user_db()
    try:
        with open(DB_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}

def save_users(users):
    init_user_db()
    with open(DB_PATH, 'w', encoding='utf-8') as f:
        json.dump(users, f, indent=2)

def get_user_by_email(email):
    users = load_users()
    return users.get(email.lower().strip())

def register_student(name, email, password, student_id, department, year):
    email = email.lower().strip()
    users = load_users()
    if email in users:
        return False, "An account with this email already exists."
    
    users[email] = {
        "name": name.strip(),
        "email": email,
        "password_hash": generate_password_hash(password, method="pbkdf2:sha256"),
        "student_id": student_id.strip(),
        "department": department.strip(),
        "year": year.strip()
    }
    save_users(users)
    return True, "Registration successful! You can now log in."

def verify_student(login_identifier, password):
    login_identifier = login_identifier.strip().lower()
    users = load_users()
    
    # Allow login by email or student_id
    user = None
    for u in users.values():
        if u.get('email', '').lower() == login_identifier or u.get('student_id', '').lower() == login_identifier:
            user = u
            break
            
    if not user:
        return None, "Invalid email/student ID or password."
    
    if not check_password_hash(user['password_hash'], password):
        return None, "Invalid email/student ID or password."
        
    return {
        "name": user["name"],
        "email": user["email"],
        "student_id": user["student_id"],
        "department": user["department"],
        "year": user["year"]
    }, "Login successful."


def list_students_safe():
    users = load_users()
    return [
        {
            "name": u.get("name", ""),
            "email": u.get("email", ""),
            "student_id": u.get("student_id", ""),
            "department": u.get("department", ""),
            "year": u.get("year", ""),
        }
        for u in users.values()
    ]


def delete_student(email):
    email = (email or "").lower().strip()
    users = load_users()
    if email not in users:
        return False, "Student account not found."
    del users[email]
    save_users(users)
    return True, "Student account deleted."


# ---------------- Admin Store ----------------

def init_admin_db():
    os.makedirs(os.path.dirname(ADMIN_DB_PATH), exist_ok=True)
    if not os.path.exists(ADMIN_DB_PATH):
        default_admins = {
            "admin@solivana.edu": {
                "name": "Dr. Meera Nair",
                "email": "admin@solivana.edu",
                "password_hash": generate_password_hash("adminpassword123", method="pbkdf2:sha256"),
                "admin_id": "ADM-2026-0001",
                "role_title": "Campus Wellness Administrator",
                "department": "Student Counseling & Wellness"
            }
        }
        with open(ADMIN_DB_PATH, 'w', encoding='utf-8') as f:
            json.dump(default_admins, f, indent=2)


def load_admins():
    init_admin_db()
    try:
        with open(ADMIN_DB_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def save_admins(admins):
    init_admin_db()
    with open(ADMIN_DB_PATH, 'w', encoding='utf-8') as f:
        json.dump(admins, f, indent=2)


def get_admin_by_email(email):
    admins = load_admins()
    return admins.get((email or "").lower().strip())


def register_admin(name, email, password, admin_id, role_title, department):
    email = email.lower().strip()
    admin_id_clean = admin_id.strip()
    admins = load_admins()

    if email in admins:
        return False, "An admin account with this email already exists."

    for a in admins.values():
        if a.get("admin_id", "").lower() == admin_id_clean.lower():
            return False, "An admin account with this Admin ID already exists."

    admins[email] = {
        "name": name.strip(),
        "email": email,
        "password_hash": generate_password_hash(password, method="pbkdf2:sha256"),
        "admin_id": admin_id_clean,
        "role_title": role_title.strip(),
        "department": department.strip()
    }
    save_admins(admins)
    return True, "Admin registration successful! Entering dashboard..."


def verify_admin(login_identifier, password):
    login_identifier = login_identifier.strip().lower()
    admins = load_admins()

    admin = None
    for a in admins.values():
        if a.get('email', '').lower() == login_identifier or a.get('admin_id', '').lower() == login_identifier:
            admin = a
            break

    if not admin:
        return None, "Invalid admin email/ID or password."

    if not check_password_hash(admin['password_hash'], password):
        return None, "Invalid admin email/ID or password."

    return {
        "name": admin["name"],
        "email": admin["email"],
        "admin_id": admin["admin_id"],
        "role_title": admin["role_title"],
        "department": admin["department"],
        "is_admin": True
    }, "Admin login successful."


def list_admins_safe():
    admins = load_admins()
    return [
        {
            "name": a.get("name", ""),
            "email": a.get("email", ""),
            "admin_id": a.get("admin_id", ""),
            "role_title": a.get("role_title", ""),
            "department": a.get("department", ""),
        }
        for a in admins.values()
    ]


def delete_admin(email, acting_admin_email=""):
    email = (email or "").lower().strip()
    acting = (acting_admin_email or "").lower().strip()
    admins = load_admins()
    if email not in admins:
        return False, "Admin account not found."
    if email == acting:
        return False, "You cannot delete your own currently logged-in admin account."
    if len(admins) <= 1:
        return False, "At least one administrator account must remain."
    del admins[email]
    save_admins(admins)
    return True, "Administrator account removed."
