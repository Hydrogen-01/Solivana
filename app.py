from collections import OrderedDict
from datetime import datetime
import os
import threading
import uuid

from flask import Flask, render_template, request, jsonify, session, send_from_directory, redirect, Response

from utils.chatbot_helpers import (
    get_chat_reply,
    get_chat_status,
    is_crisis_message,
    is_serious_message,
    suggest_actions_for_message,
    detect_navigation_intent,
    load_env_file,
)
from utils.assessment_tools import start_assessment, process_answer
from utils.user_db import (
    verify_student,
    register_student,
    get_user_by_email,
    list_students_safe,
    delete_student,
    verify_admin,
    register_admin,
    get_admin_by_email,
    list_admins_safe,
    delete_admin,
)
from utils.admin_settings import (
    apply_llm_settings_to_env,
    get_public_llm_settings,
    update_llm_settings,
    get_announcement,
    update_announcement,
    get_helplines,
    save_helplines,
    increment_metric,
    get_metrics,
)
from utils.chat_db import (
    create_conversation,
    list_conversations,
    get_conversation,
    rename_conversation,
    delete_conversation,
    append_message,
    get_history_for_llm,
)
from utils.content_db import (
    ALLOWED_SECTIONS as CONTENT_SECTIONS,
    list_items as list_content_items,
    create_item as create_content_item,
    update_item as update_content_item,
    delete_item as delete_content_item,
)
from utils.captcha import generate_captcha_code, generate_captcha_svg

# Load local .env if present, then apply any runtime admin overrides
load_env_file()
apply_llm_settings_to_env()

app = Flask(__name__, instance_relative_config=True)

# Load base config, then optional instance-specific config, then env overrides
app.config.from_pyfile(os.path.join(app.root_path, 'config.py'))
app.config.from_pyfile('config.py', silent=True)

env_secret = os.getenv('SECRET_KEY')
if env_secret:
    app.config['SECRET_KEY'] = env_secret
elif not app.config.get('SECRET_KEY'):
    app.config['SECRET_KEY'] = os.urandom(24).hex()

# Allow explicit env override for cookie security when deployed behind HTTPS
if os.getenv('SESSION_COOKIE_SECURE') is not None:
    app.config['SESSION_COOKIE_SECURE'] = os.getenv('SESSION_COOKIE_SECURE', 'false').lower() == 'true'

# Server-side bounded conversation store (avoids Flask's ~4 KB browser cookie limit)
_MAX_HISTORY_TURNS = 20
_MAX_SESSIONS = 1000
_history_lock = threading.Lock()
_chat_histories = OrderedDict()


def _get_chat_sid():
    sid = session.get('chat_sid')
    if not sid:
        sid = uuid.uuid4().hex
        session['chat_sid'] = sid
    return sid


def _get_history(sid):
    with _history_lock:
        history = _chat_histories.get(sid)
        if history is not None:
            _chat_histories.move_to_end(sid)
            return list(history)
        return []


def _append_history(sid, user_msg, bot_msg):
    with _history_lock:
        history = _chat_histories.get(sid, [])
        history.append({
            'user': user_msg,
            'bot': bot_msg,
            'time': datetime.now().strftime("%H:%M"),
        })
        if len(history) > _MAX_HISTORY_TURNS:
            history = history[-_MAX_HISTORY_TURNS:]
        _chat_histories[sid] = history
        _chat_histories.move_to_end(sid)
        while len(_chat_histories) > _MAX_SESSIONS:
            _chat_histories.popitem(last=False)


def _clear_history(sid):
    with _history_lock:
        _chat_histories.pop(sid, None)


# Make current student/admin user accessible in all templates
@app.context_processor
def inject_user():
    active_profile = session.get('user') or session.get('admin')
    return {
        'user': active_profile,
        'current_user': active_profile,
        'admin': session.get('admin'),
        'is_admin': bool(session.get('admin')),
        'campus_announcement': get_announcement(),
        'crisis_helplines': get_helplines(),
    }


# Require student or admin authentication before accessing the portal
@app.before_request
def require_student_login():
    public_paths = {
        '/health',
        '/privacy', '/privacy.html',
        '/login', '/login.html',
        '/api/captcha-image',
        '/api/login', '/api/register',
        '/api/admin/login', '/api/admin/register',
        '/auth/google', '/auth/google/callback',
        '/logout',
    }
    if request.path in public_paths:
        return None
    if (request.path.startswith('/static') or
        request.path.endswith('.css') or
        request.path.endswith('.js') or
        request.path.endswith('.ico') or
        request.path.endswith('.png') or
        request.path.endswith('.jpg')):
        return None
    if request.path in ('/admin', '/admin.html') or request.path.startswith('/api/admin/'):
        if not session.get('admin'):
            if request.path.startswith('/api/'):
                return jsonify({'error': 'Admin authentication required', 'redirect': '/login.html?portal=admin'}), 401
            return redirect('/login.html?portal=admin')
        return None
    if not (session.get('user') or session.get('admin')):
        if request.path.startswith('/api/') or request.path in ('/chat', '/chat/reset') or request.path.startswith('/screener/'):
            return jsonify({'error': 'Authentication required', 'redirect': '/login.html'}), 401
        return redirect('/login.html')


# Public Privacy Policy page (required for Google OAuth production publishing)
@app.route('/privacy')
@app.route('/privacy.html')
def privacy():
    return render_template('privacy.html')


# Health check endpoint for cloud hosting platforms
@app.route('/health')
def health():
    return jsonify({'status': 'ok', 'chat': get_chat_status()})


# Public chat engine status (never leaks API keys)
@app.route('/api/chat-status')
def chat_status():
    return jsonify(get_chat_status())


# Lightweight session role endpoint for unified navbar
@app.route('/api/me')
def api_me():
    profile = session.get('admin') or session.get('user') or {}
    return jsonify({
        'is_admin': bool(session.get('admin')),
        'name': profile.get('name', ''),
        'email': profile.get('email', ''),
        'role': 'Admin' if session.get('admin') else 'Member',
    })


def _remember_account(profile, is_admin=False):
    if not profile or not profile.get('email'):
        return
    email = profile['email'].lower().strip()
    accounts = list(session.get('accounts', []))
    accounts = [a for a in accounts if not (a.get('email', '').lower() == email and bool(a.get('is_admin')) == bool(is_admin))]
    accounts.insert(0, {
        'email': email,
        'name': profile.get('name', email.split('@')[0]),
        'is_admin': bool(is_admin),
        'profile': dict(profile),
    })
    session['accounts'] = accounts[:8]
    session.modified = True


def _activate_account(profile, is_admin=False):
    if is_admin:
        session['admin'] = dict(profile)
        session.pop('user', None)
    else:
        session['user'] = dict(profile)
        session.pop('admin', None)
    _remember_account(profile, is_admin=is_admin)


@app.route('/api/accounts', methods=['GET'])
def api_list_accounts():
    active_admin = session.get('admin')
    active_user = session.get('user')
    active = active_admin or active_user
    accounts = list(session.get('accounts', []))
    if active and not any(a.get('email', '').lower() == (active.get('email') or '').lower() and bool(a.get('is_admin')) == bool(active_admin) for a in accounts):
        _remember_account(active, is_admin=bool(active_admin))
        accounts = list(session.get('accounts', []))
    return jsonify({
        'active_email': (active or {}).get('email', ''),
        'active_is_admin': bool(active_admin),
        'accounts': [
            {
                'email': a.get('email', ''),
                'name': a.get('name', ''),
                'is_admin': bool(a.get('is_admin')),
            }
            for a in accounts
        ],
    })


@app.route('/api/accounts/switch', methods=['POST'])
def api_switch_account():
    data = request.get_json(silent=True) or {}
    target_email = (data.get('email') or '').lower().strip()
    target_admin = bool(data.get('is_admin'))
    accounts = list(session.get('accounts', []))
    match = next(
        (a for a in accounts if a.get('email', '').lower() == target_email and bool(a.get('is_admin')) == target_admin),
        None,
    )
    if not match:
        return jsonify({'success': False, 'message': 'Account not found in this session.'}), 404
    _activate_account(match.get('profile', {}), is_admin=target_admin)
    return jsonify({'success': True, 'redirect': '/admin' if target_admin else '/'})


@app.route('/switch-account')
def switch_account():
    sid = session.get('chat_sid')
    if sid:
        _clear_history(sid)
    session.pop('user', None)
    session.pop('admin', None)
    session.pop('assessment', None)
    session.pop('chat_sid', None)
    portal = request.args.get('portal', '').lower()
    if portal == 'admin':
        return redirect('/login.html?portal=admin')
    return redirect('/login.html')


# Captcha verification image endpoint
@app.route('/api/captcha-image')
def captcha_image():
    code = generate_captcha_code(5)
    session['captcha'] = code
    svg_data = generate_captcha_svg(code)
    return Response(svg_data, mimetype='image/svg+xml')


# Google OAuth 2.0 Sign-In / Sign-Up (zero extra dependencies)
@app.route('/auth/google')
def auth_google():
    import urllib.parse
    client_id = os.getenv('GOOGLE_CLIENT_ID', '').strip()
    client_secret = os.getenv('GOOGLE_CLIENT_SECRET', '').strip()
    if not (client_id and client_secret):
        return redirect('/login.html?oauth=unconfigured')

    state = uuid.uuid4().hex
    session['google_oauth_state'] = state
    session['google_oauth_portal'] = 'admin' if request.args.get('portal', '').lower() == 'admin' else 'member'
    redirect_uri = os.getenv('GOOGLE_REDIRECT_URI', '').strip() or (request.url_root.rstrip('/') + '/auth/google/callback')
    params = urllib.parse.urlencode({
        'client_id': client_id,
        'redirect_uri': redirect_uri,
        'response_type': 'code',
        'scope': 'openid email profile',
        'state': state,
        'prompt': 'select_account',
    })
    return redirect('https://accounts.google.com/o/oauth2/v2/auth?' + params)


@app.route('/auth/google/callback')
def auth_google_callback():
    import json
    import urllib.parse
    import urllib.request

    code = request.args.get('code', '').strip()
    state = request.args.get('state', '').strip()
    expected_state = session.pop('google_oauth_state', '')
    portal = session.pop('google_oauth_portal', 'member')
    if not code or not state or state != expected_state:
        return redirect('/login.html?oauth=failed')

    client_id = os.getenv('GOOGLE_CLIENT_ID', '').strip()
    client_secret = os.getenv('GOOGLE_CLIENT_SECRET', '').strip()
    redirect_uri = os.getenv('GOOGLE_REDIRECT_URI', '').strip() or (request.url_root.rstrip('/') + '/auth/google/callback')
    try:
        token_body = urllib.parse.urlencode({
            'code': code,
            'client_id': client_id,
            'client_secret': client_secret,
            'redirect_uri': redirect_uri,
            'grant_type': 'authorization_code',
        }).encode('utf-8')
        token_req = urllib.request.Request(
            'https://oauth2.googleapis.com/token',
            data=token_body,
            headers={'Content-Type': 'application/x-www-form-urlencoded'},
            method='POST',
        )
        with urllib.request.urlopen(token_req, timeout=15) as resp:
            tokens = json.loads(resp.read().decode('utf-8'))
        access_token = tokens.get('access_token')
        if not access_token:
            return redirect('/login.html?oauth=failed')

        info_req = urllib.request.Request(
            'https://www.googleapis.com/oauth2/v3/userinfo',
            headers={'Authorization': f'Bearer {access_token}'},
        )
        with urllib.request.urlopen(info_req, timeout=15) as resp:
            profile = json.loads(resp.read().decode('utf-8'))
        email = (profile.get('email') or '').lower().strip()
        name = (profile.get('name') or email.split('@')[0] or 'Solivana Member').strip()
        if not email:
            return redirect('/login.html?oauth=failed')

        # Auto-detect existing account role first (keeps Member & Admin accounts distinct!)
        existing_admin = get_admin_by_email(email)
        existing_user = get_user_by_email(email)

        if existing_admin and not existing_user:
            session['admin'] = {
                'name': existing_admin.get('name', name),
                'email': email,
                'admin_id': existing_admin.get('admin_id', ''),
                'role_title': existing_admin.get('role_title', 'Administrator'),
                'department': existing_admin.get('department', 'Student Counseling & Wellness'),
                'is_admin': True,
            }
            _remember_account(session['admin'], is_admin=True)
            session.pop('user', None)
            return redirect('/admin')

        if existing_user and not existing_admin:
            session['user'] = {
                'name': existing_user.get('name', name),
                'email': email,
                'student_id': existing_user.get('student_id', ''),
                'department': existing_user.get('department', 'Google Account'),
                'year': existing_user.get('year', 'Member'),
            }
            _remember_account(session['user'], is_admin=False)
            session.pop('admin', None)
            return redirect('/')

        # If email exists in BOTH legacy stores, respect portal clicked (or Admin if admin)
        if existing_admin and existing_user:
            if portal == 'admin':
                session['admin'] = {
                    'name': existing_admin.get('name', name),
                    'email': email,
                    'admin_id': existing_admin.get('admin_id', ''),
                    'role_title': existing_admin.get('role_title', 'Administrator'),
                    'department': existing_admin.get('department', 'Student Counseling & Wellness'),
                    'is_admin': True,
                }
                _remember_account(session['admin'], is_admin=True)
                session.pop('user', None)
                return redirect('/admin')
            session['user'] = {
                'name': existing_user.get('name', name),
                'email': email,
                'student_id': existing_user.get('student_id', ''),
                'department': existing_user.get('department', 'Google Account'),
                'year': existing_user.get('year', 'Member'),
            }
            _remember_account(session['user'], is_admin=False)
            session.pop('admin', None)
            return redirect('/')

        # Brand new account: create in the chosen store
        if portal == 'admin':
            admin_id = f"ADM-{datetime.now().year}-{uuid.uuid4().hex[:4].upper()}"
            register_admin(name, email, uuid.uuid4().hex, admin_id, 'Administrator', 'Student Counseling & Wellness')
            created_admin = get_admin_by_email(email) or {}
            session['admin'] = {
                'name': created_admin.get('name', name),
                'email': email,
                'admin_id': created_admin.get('admin_id', admin_id),
                'role_title': created_admin.get('role_title', 'Administrator'),
                'department': created_admin.get('department', 'Student Counseling & Wellness'),
                'is_admin': True,
            }
            _remember_account(session['admin'], is_admin=True)
            session.pop('user', None)
            return redirect('/admin')

        member_id = 'SOL-G-' + uuid.uuid4().hex[:5].upper()
        register_student(name, email, uuid.uuid4().hex, member_id, 'Google Account', 'Member')
        created_user = get_user_by_email(email) or {}
        session['user'] = {
            'name': created_user.get('name', name),
            'email': email,
            'student_id': created_user.get('student_id', member_id),
            'department': created_user.get('department', 'Google Account'),
            'year': created_user.get('year', 'Member'),
        }
        _remember_account(session['user'], is_admin=False)
        session.pop('admin', None)
        return redirect('/')
    except Exception:
        return redirect('/login.html?oauth=failed')


# Student login API
@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.get_json(silent=True) or {}
    identifier = data.get('identifier', '').strip()
    password = data.get('password', '')
    captcha = data.get('captcha', '').strip()

    expected_captcha = session.get('captcha', '')
    if not captcha or captcha.upper() != expected_captcha.upper():
        return jsonify({'success': False, 'message': 'Incorrect verification CAPTCHA code. Please try again.'})

    user, msg = verify_student(identifier, password)
    if not user:
        return jsonify({'success': False, 'message': msg})

    session['user'] = user
    _remember_account(user, is_admin=False)
    session.pop('admin', None)
    session.pop('captcha', None)
    return jsonify({'success': True, 'user': user, 'redirect': '/'})


# Student registration API
@app.route('/api/register', methods=['POST'])
def api_register():
    data = request.get_json(silent=True) or {}
    name = data.get('name', '').strip()
    email = data.get('email', '').strip()
    student_id = data.get('student_id', '').strip()
    department = data.get('department', '').strip()
    year = data.get('year', '').strip()
    password = data.get('password', '')
    captcha = data.get('captcha', '').strip()

    expected_captcha = session.get('captcha', '')
    if not captcha or captcha.upper() != expected_captcha.upper():
        return jsonify({'success': False, 'message': 'Incorrect verification CAPTCHA code. Please try again.'})

    if not (name and email and student_id and department and year and password):
        return jsonify({'success': False, 'message': 'Please fill out all student fields.'})

    if len(password) < 6:
        return jsonify({'success': False, 'message': 'Password must be at least 6 characters long.'})

    if get_admin_by_email(email):
        return jsonify({'success': False, 'message': 'This email is already registered as an Admin account. Please sign in via Admin Console.'})

    success, msg = register_student(name, email, password, student_id, department, year)
    if not success:
        return jsonify({'success': False, 'message': msg})

    user = {
        'name': name,
        'email': email,
        'student_id': student_id,
        'department': department,
        'year': year,
    }
    session['user'] = user
    _remember_account(user, is_admin=False)
    session.pop('admin', None)
    session.pop('captcha', None)
    return jsonify({'success': True, 'message': 'Registration successful!', 'redirect': '/'})


# Admin login API
@app.route('/api/admin/login', methods=['POST'])
def api_admin_login():
    data = request.get_json(silent=True) or {}
    identifier = data.get('identifier', '').strip()
    password = data.get('password', '')
    captcha = data.get('captcha', '').strip()

    expected_captcha = session.get('captcha', '')
    if not captcha or captcha.upper() != expected_captcha.upper():
        return jsonify({'success': False, 'message': 'Incorrect verification CAPTCHA code. Please try again.'})

    admin, msg = verify_admin(identifier, password)
    if not admin:
        return jsonify({'success': False, 'message': msg})

    session['admin'] = admin
    _remember_account(admin, is_admin=True)
    session.pop('user', None)
    session.pop('captcha', None)
    return jsonify({'success': True, 'admin': admin, 'redirect': '/admin'})


# Admin registration API
@app.route('/api/admin/register', methods=['POST'])
def api_admin_register():
    data = request.get_json(silent=True) or {}
    name = data.get('name', '').strip()
    email = data.get('email', '').strip()
    admin_id = data.get('admin_id', '').strip() or f"ADM-{datetime.now().year}-{uuid.uuid4().hex[:4].upper()}"
    role_title = data.get('role_title', '').strip()
    department = data.get('department', '').strip()
    password = data.get('password', '')
    invite_code = data.get('invite_code', '').strip()
    captcha = data.get('captcha', '').strip()

    expected_captcha = session.get('captcha', '')
    if not captcha or captcha.upper() != expected_captcha.upper():
        return jsonify({'success': False, 'message': 'Incorrect verification CAPTCHA code. Please try again.'})

    required_invite = os.getenv('ADMIN_INVITE_CODE', '').strip()
    if required_invite and invite_code != required_invite:
        return jsonify({'success': False, 'message': 'Invalid admin invite code.'})

    if not (name and email and admin_id and role_title and department and password):
        return jsonify({'success': False, 'message': 'Please fill out all admin fields.'})

    if len(password) < 6:
        return jsonify({'success': False, 'message': 'Password must be at least 6 characters long.'})

    if get_user_by_email(email):
        return jsonify({'success': False, 'message': 'This email is already registered as a Personal account. Please sign in via Personal Portal.'})

    success, msg = register_admin(name, email, password, admin_id, role_title, department)
    if not success:
        return jsonify({'success': False, 'message': msg})

    admin = {
        'name': name,
        'email': email,
        'admin_id': admin_id,
        'role_title': role_title,
        'department': department,
        'is_admin': True,
    }
    session['admin'] = admin
    session.pop('captcha', None)
    return jsonify({'success': True, 'message': msg, 'admin': admin, 'redirect': '/admin'})


# Admin overview API
@app.route('/api/admin/overview', methods=['GET'])
def api_admin_overview():
    students = list_students_safe()
    admins = list_admins_safe()
    departments = sorted({s['department'] for s in students if s.get('department')})
    with _history_lock:
        active_sessions = len(_chat_histories)
    return jsonify({
        'students': students,
        'admins': admins,
        'stats': {
            'total_students': len(students),
            'total_admins': len(admins),
            'total_departments': len(departments),
            'active_sessions': active_sessions,
        },
        'metrics': get_metrics(),
        'chat_status': get_chat_status(),
    })


# Admin settings API (AI provider keys, announcement, crisis helplines)
@app.route('/api/admin/settings', methods=['GET'])
def api_admin_settings():
    return jsonify({
        'llm': get_public_llm_settings(),
        'chat_status': get_chat_status(),
        'announcement': get_announcement(),
        'helplines': get_helplines(),
    })


@app.route('/api/admin/settings/llm', methods=['POST'])
def api_admin_update_llm():
    data = request.get_json(silent=True) or {}
    llm_settings = update_llm_settings(data)
    return jsonify({
        'success': True,
        'message': 'AI Chatbot settings saved and applied live!',
        'llm': llm_settings,
        'chat_status': get_chat_status(),
    })


@app.route('/api/admin/settings/announcement', methods=['POST'])
def api_admin_update_announcement():
    data = request.get_json(silent=True) or {}
    text = update_announcement(data.get('announcement', ''))
    return jsonify({
        'success': True,
        'message': 'Campus announcement updated.' if text else 'Campus announcement cleared.',
        'announcement': text,
    })


@app.route('/api/admin/settings/helplines', methods=['POST'])
def api_admin_update_helplines():
    data = request.get_json(silent=True) or {}
    ok, result = save_helplines(data.get('helplines', []))
    if not ok:
        return jsonify({'success': False, 'message': result}), 400
    return jsonify({
        'success': True,
        'message': 'Crisis helplines updated.',
        'helplines': result,
    })


@app.route('/api/admin/students/<path:email>', methods=['DELETE'])
def api_admin_delete_student(email):
    ok, msg = delete_student(email)
    return jsonify({'success': ok, 'message': msg}), (200 if ok else 404)


@app.route('/api/admin/admins/<path:email>', methods=['DELETE'])
def api_admin_delete_admin(email):
    acting_email = (session.get('admin') or {}).get('email', '')
    ok, msg = delete_admin(email, acting_admin_email=acting_email)
    return jsonify({'success': ok, 'message': msg}), (200 if ok else 400)


# Public read + Admin-only CRUD for page content (ASMR videos, podcasts, ebooks, blogs)
@app.route('/api/content/<section>', methods=['GET'])
def api_get_content(section):
    if section not in CONTENT_SECTIONS:
        return jsonify({'error': 'Unknown section'}), 404
    return jsonify({'items': list_content_items(section)})


# Contact Us Inbox (students submit, admins view/delete)
_MESSAGES_PATH = os.path.join(app.root_path, 'instance', 'messages.json')
_messages_lock = threading.Lock()


def _load_messages():
    os.makedirs(os.path.dirname(_MESSAGES_PATH), exist_ok=True)
    if not os.path.exists(_MESSAGES_PATH):
        return []
    try:
        with open(_MESSAGES_PATH, 'r', encoding='utf-8') as f:
            data = __import__('json').load(f)
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _save_messages(items):
    os.makedirs(os.path.dirname(_MESSAGES_PATH), exist_ok=True)
    with open(_MESSAGES_PATH, 'w', encoding='utf-8') as f:
        __import__('json').dump(items, f, indent=2)


@app.route('/api/contact', methods=['POST'])
def api_submit_contact():
    data = request.get_json(silent=True) or {}
    name = str(data.get('name', '')).strip()
    email = str(data.get('email', '')).strip()
    topic = str(data.get('topic', 'General Support')).strip()[:60]
    message = str(data.get('message', '')).strip()
    if not (name and email and message):
        return jsonify({'success': False, 'message': 'Please fill in your name, email, and message.'}), 400
    entry = {
        'id': uuid.uuid4().hex[:10],
        'name': name[:100],
        'email': email[:120],
        'topic': topic,
        'message': message[:1500],
        'created_at': datetime.now().strftime('%Y-%m-%d %H:%M'),
    }
    with _messages_lock:
        items = _load_messages()
        items.insert(0, entry)
        _save_messages(items[:200])
    return jsonify({'success': True, 'message': 'Thank you for reaching out. Our team has received your message.'}), 201


@app.route('/api/admin/messages', methods=['GET'])
def api_admin_list_messages():
    with _messages_lock:
        return jsonify({'messages': _load_messages()})


@app.route('/api/admin/messages/<msg_id>', methods=['DELETE'])
def api_admin_delete_message(msg_id):
    with _messages_lock:
        items = _load_messages()
        new_items = [m for m in items if m.get('id') != msg_id]
        if len(new_items) == len(items):
            return jsonify({'success': False, 'message': 'Message not found.'}), 404
        _save_messages(new_items)
    return jsonify({'success': True})


@app.route('/api/admin/content/<section>', methods=['POST'])
def api_admin_create_content(section):
    data = request.get_json(silent=True) or {}
    ok, result = create_content_item(section, data)
    if not ok:
        return jsonify({'success': False, 'message': result}), 400
    return jsonify({'success': True, 'item': result}), 201


@app.route('/api/admin/content/<section>/<item_id>', methods=['PUT'])
def api_admin_update_content(section, item_id):
    data = request.get_json(silent=True) or {}
    ok, result = update_content_item(section, item_id, data)
    if not ok:
        return jsonify({'success': False, 'message': result}), 400
    return jsonify({'success': True, 'item': result})


@app.route('/api/admin/content/<section>/<item_id>', methods=['DELETE'])
def api_admin_delete_content(section, item_id):
    ok, msg = delete_content_item(section, item_id)
    return jsonify({'success': ok, 'message': msg}), (200 if ok else 404)


# Logout endpoint
@app.route('/logout')
def logout():
    sid = session.get('chat_sid')
    if sid:
        _clear_history(sid)
    was_admin = bool(session.get('admin')) and not bool(session.get('user'))
    session.pop('user', None)
    session.pop('admin', None)
    session.pop('accounts', None)
    session.pop('assessment', None)
    session.pop('chat_sid', None)
    return redirect('/login.html?portal=admin' if was_admin else '/login.html')


RESOURCES = {
    'breathing': {
        'title': 'Box Breathing (4-4-4-4)',
        'content': 'Follow the gentle rhythm below: Inhale for 4 seconds, hold for 4 seconds, exhale for 4 seconds, and hold for 4 seconds. Repeat 4 cycles to calm your nervous system.',
        'type': 'breathing_widget',
    },
    'grounding': {
        'title': '5-4-3-2-1 Grounding Exercise',
        'content': (
            'Look around and slowly name:\n'
            '• 5 things you can see\n'
            '• 4 things you can physically touch\n'
            '• 3 sounds you can hear\n'
            '• 2 things you can smell\n'
            '• 1 slow, steady exhale\n\n'
            'This brings racing thoughts back into the present moment.'
        ),
        'type': 'exercise',
    },
    'sleep_meditation': {
        'title': 'Guided Sleep Wind-Down',
        'content': (
            'Settle into a comfortable position and dim your screen. Let your jaw unclench and your shoulders drop. '
            'Breathe in slowly for 4 counts, exhale gently for 6 counts. With each exhale, imagine letting go of one tension—'
            'first your forehead, then your hands, then your legs. For soothing ambient audio, visit the Sleep page below.'
        ),
        'type': 'page_link',
        'page_url': '/sleep.html',
        'page_label': 'Open Sleep Sounds & Tips',
    },
    'campus_resources': {
        'title': 'Campus & 24/7 Support Resources',
        'content': (
            'Campus Counseling Center: Mon–Fri, 9:00 AM – 5:00 PM (Student Activity Building, Room 204).\n'
            'Tele-MANAS (24/7 Free Govt. Helpline): 14416 or 1800-891-4416\n'
            'Vandrevala Foundation (24/7 Free): +91 9999 666 555\n'
            'Emergency Services: 112'
        ),
        'type': 'page_link',
        'page_url': '/resources.html',
        'page_label': 'View All Helplines & Resources',
    },
}


# Root static file helpers to support relative asset links
@app.route('/<string:file_name>.css')
def serve_css(file_name):
    return send_from_directory(os.path.join(app.root_path, 'static', 'css'), f"{file_name}.css")


@app.route('/<string:file_name>.js')
def serve_js(file_name):
    return send_from_directory(os.path.join(app.root_path, 'static', 'js'), f"{file_name}.js")


@app.route('/logo.png')
def serve_logo():
    return send_from_directory(os.path.join(app.root_path, 'static', 'images'), 'logo.png')


@app.route('/favicon.ico')
@app.route('/favicon.png')
def serve_favicon():
    return send_from_directory(os.path.join(app.root_path, 'static', 'images'), 'favicon.png')


# Page routes
@app.route('/')
@app.route('/index.html')
def home():
    active = session.get('user') or session.get('admin')
    if not active:
        return redirect('/login.html')
    return render_template('index.html', user=active)


@app.route('/chatbot')
@app.route('/chatbot.html')
def chatbot():
    return render_template('chatbot.html')


@app.route('/doctors')
@app.route('/doctors.html')
def doctors():
    return render_template('doctors.html')


@app.route('/blog')
@app.route('/blog.html')
def blog():
    return render_template('blog.html')


@app.route('/ebook')
@app.route('/ebook.html')
def ebook():
    return render_template('ebook.html')


@app.route('/journal')
@app.route('/journal.html')
def journal():
    return render_template('journal.html')


@app.route('/meditation')
@app.route('/meditation.html')
def meditation():
    return render_template('meditation.html')


@app.route('/podcast')
@app.route('/podcast.html')
def podcast():
    return render_template('podcast.html')


@app.route('/sleep')
@app.route('/sleep.html')
def sleep():
    return render_template('sleep.html')


@app.route('/asmr')
@app.route('/asmr.html')
def asmr():
    return render_template('asmr.html')


@app.route('/login')
@app.route('/login.html')
def login():
    if request.args.get('add') == '1':
        return render_template('login.html', admin_invite_required=bool(os.getenv('ADMIN_INVITE_CODE', '').strip()))
    portal = request.args.get('portal', '').lower()
    if portal == 'admin' and session.get('admin'):
        return redirect('/admin')
    if portal != 'admin' and session.get('user'):
        return redirect('/')
    if not portal and session.get('admin') and not session.get('user'):
        return redirect('/admin')
    return render_template('login.html', admin_invite_required=bool(os.getenv('ADMIN_INVITE_CODE', '').strip()))


@app.route('/admin')
@app.route('/admin.html')
def admin_dashboard():
    students = list_students_safe()
    admins = list_admins_safe()
    departments = sorted({s['department'] for s in students if s.get('department')})
    with _history_lock:
        active_sessions = len(_chat_histories)
    return render_template(
        'admin.html',
        admin=session['admin'],
        students=students,
        admins=admins,
        stats={
            'total_students': len(students),
            'total_admins': len(admins),
            'total_departments': len(departments),
            'active_sessions': active_sessions,
        },
        metrics=get_metrics(),
        chat_status=get_chat_status(),
        llm_settings=get_public_llm_settings(),
        announcement=get_announcement(),
        helplines=get_helplines(),
    )


@app.route('/counselling')
@app.route('/counselling.html')
def counselling():
    return render_template('counselling.html')


@app.route('/resources')
@app.route('/resources.html')
def resources():
    return render_template('resources.html')


@app.route('/contact')
@app.route('/contact.html')
def contact():
    return render_template('contact.html')


@app.route('/about')
@app.route('/about.html')
def about():
    return render_template('about.html')


CAMPUS_SPECIALISTS = [
    {
        'name': 'Dr. Sinchan Das',
        'role': 'Clinical Psychologist · Assistant Professor',
        'contact': '900706135',
        'tel': '900706135',
        'url': '/doctors.html',
    },
    {
        'name': 'Dr. Alok Chowdhury',
        'role': 'HOD Psychology',
        'contact': '6306492616',
        'tel': '6306492616',
        'url': '/doctors.html',
    },
    {
        'name': 'Mr. Samim Ali',
        'role': 'Physician Assistant · Tutor',
        'contact': '8648838191',
        'tel': '8648838191',
        'url': '/doctors.html',
    },
]


def _current_owner_email():
    profile = session.get('user') or session.get('admin') or {}
    return (profile.get('email') or 'anonymous').lower().strip()


# Conversation History CRUD API (SQLite, strictly scoped to logged-in user)
@app.route('/api/conversations', methods=['GET'])
def api_list_conversations():
    q = request.args.get('q', '')
    return jsonify({'conversations': list_conversations(_current_owner_email(), q)})


@app.route('/api/conversations', methods=['POST'])
def api_create_conversation():
    data = request.get_json(silent=True) or {}
    conv = create_conversation(_current_owner_email(), data.get('title', 'New chat'))
    return jsonify({'success': True, 'conversation': conv}), 201


@app.route('/api/conversations/<conv_id>', methods=['GET'])
def api_get_conversation(conv_id):
    conv = get_conversation(_current_owner_email(), conv_id)
    if not conv:
        return jsonify({'error': 'Conversation not found'}), 404
    return jsonify({'conversation': conv})


@app.route('/api/conversations/<conv_id>', methods=['PATCH'])
def api_rename_conversation(conv_id):
    data = request.get_json(silent=True) or {}
    title = (data.get('title') or '').strip()
    if not title:
        return jsonify({'success': False, 'message': 'Title cannot be empty.'}), 400
    updated = rename_conversation(_current_owner_email(), conv_id, title)
    if not updated:
        return jsonify({'success': False, 'message': 'Conversation not found.'}), 404
    return jsonify({'success': True, 'conversation': updated})


@app.route('/api/conversations/<conv_id>', methods=['DELETE'])
def api_delete_conversation(conv_id):
    ok = delete_conversation(_current_owner_email(), conv_id)
    if not ok:
        return jsonify({'success': False, 'message': 'Conversation not found.'}), 404
    return jsonify({'success': True})


@app.route('/api/conversations/<conv_id>/acknowledge-warning', methods=['POST'])
def api_acknowledge_warning(conv_id):
    if not get_conversation(_current_owner_email(), conv_id):
        return jsonify({'success': False, 'message': 'Conversation not found.'}), 404
    acked = session.get('heavy_ack', [])
    if conv_id not in acked:
        acked.append(conv_id)
        session['heavy_ack'] = acked[-50:]
        session.modified = True
    return jsonify({'success': True, 'acknowledged': True})


# Chat API endpoint (persists to SQLite conversations when logged in)
@app.route('/chat', methods=['POST'])
def chat():
    data = request.get_json(silent=True) or {}
    user_message = (data.get('message') or '').strip()
    sid = _get_chat_sid()
    owner_email = _current_owner_email()
    conv_id = (data.get('conversation_id') or '').strip()

    if not user_message:
        return jsonify({'response': "I'm here whenever you're ready to share. How are you feeling today?"})

    # Ensure conversation exists and belongs to the current user
    conv_title = None
    if not conv_id or not get_conversation(owner_email, conv_id):
        created = create_conversation(owner_email, "New chat")
        conv_id = created['id']
        conv_title = created['title']

    # Safety first: crisis messages always bypass any active screener & cloud API
    if is_crisis_message(user_message):
        increment_metric('total_chats')
        increment_metric('crisis_alerts')
        session.pop('assessment', None)
        bot_response, meta = get_chat_reply(user_message, [])
        conv_title = append_message(owner_email, conv_id, 'user', user_message, is_crisis=False) or conv_title
        append_message(owner_email, conv_id, 'bot', bot_response, is_crisis=True)
        _append_history(sid, user_message, bot_response)
        acked_list = session.get('heavy_ack', [])
        return jsonify({
            'response': bot_response,
            'is_crisis': True,
            'is_serious': True,
            'needs_warning_ack': conv_id not in acked_list,
            'helplines': get_helplines(),
            'specialists': CAMPUS_SPECIALISTS,
            'meta': meta,
            'conversation_id': conv_id,
            'conversation_title': conv_title,
        })

    # Active PHQ-2 / GAD-2 screener handling
    if 'assessment' in session:
        if user_message.lower() in ('cancel', 'stop', 'exit', 'quit'):
            session.pop('assessment', None)
            reply = "No problem—we've paused the screener. Feel free to talk about whatever is on your mind."
            conv_title = append_message(owner_email, conv_id, 'user', user_message) or conv_title
            append_message(owner_email, conv_id, 'bot', reply)
            return jsonify({
                'response': reply,
                'meta': get_chat_status(),
                'conversation_id': conv_id,
                'conversation_title': conv_title,
            })

        assessment = session['assessment']
        result = process_answer(assessment, user_message)
        if result.get('completed'):
            session.pop('assessment', None)
        else:
            session['assessment'] = assessment
            session.modified = True
        result['conversation_id'] = conv_id
        result['conversation_title'] = conv_title
        return jsonify(result)

    # Natural-language page navigation intent (never overrides crisis handling!)
    nav_target = detect_navigation_intent(user_message)
    if nav_target and nav_target.get('admin_only') and not session.get('admin'):
        nav_target = None

    if nav_target:
        reply_text = f"Sure — taking you to **{nav_target['label']}** now."
        conv_title = append_message(owner_email, conv_id, 'user', user_message) or conv_title
        append_message(owner_email, conv_id, 'bot', reply_text)
        _append_history(sid, user_message, reply_text)
        return jsonify({
            'response': reply_text,
            'is_crisis': False,
            'is_serious': False,
            'needs_warning_ack': False,
            'navigate': {'url': nav_target['url'], 'label': nav_target['label'], 'auto': True},
            'meta': get_chat_status(),
            'conversation_id': conv_id,
            'conversation_title': conv_title,
        })

    # Normal LLM / fallback response (attach psychiatrist & helpline cards on serious factors)
    increment_metric('total_chats')
    serious = is_serious_message(user_message)
    acked_list = session.get('heavy_ack', [])
    needs_ack = bool(serious and conv_id not in acked_list)
    history = get_history_for_llm(owner_email, conv_id) or _get_history(sid)
    conv_title = append_message(owner_email, conv_id, 'user', user_message) or conv_title
    bot_response, meta = get_chat_reply(user_message, history)
    append_message(owner_email, conv_id, 'bot', bot_response, is_crisis=meta.get('is_crisis', False))
    _append_history(sid, user_message, bot_response)

    payload = {
        'response': bot_response,
        'is_crisis': meta.get('is_crisis', False),
        'is_serious': serious,
        'needs_warning_ack': needs_ack,
        'suggestions': suggest_actions_for_message(user_message),
        'meta': meta,
        'conversation_id': conv_id,
        'conversation_title': conv_title,
    }
    if serious:
        payload['helplines'] = get_helplines()
        payload['specialists'] = CAMPUS_SPECIALISTS
    return jsonify(payload)


@app.route('/chat/reset', methods=['POST'])
def chat_reset():
    sid = session.get('chat_sid')
    if sid:
        _clear_history(sid)
    session.pop('assessment', None)
    return jsonify({'success': True})


@app.route('/screener/<screener_type>', methods=['GET'])
def start_screener(screener_type):
    assessment = start_assessment(screener_type)
    if assessment is None:
        return jsonify({'error': 'Unknown screener type. Use phq2 or gad2.'}), 400

    increment_metric('screeners_started')
    session['assessment'] = assessment
    session.modified = True
    return jsonify({
        'type': assessment['type'],
        'name': assessment['name'],
        'question': assessment['questions'][0],
        'options': assessment['options'],
        'question_number': 1,
        'total_questions': len(assessment['questions']),
    })


@app.route('/screener/cancel', methods=['POST'])
def cancel_screener():
    session.pop('assessment', None)
    return jsonify({'success': True})


@app.route('/resources/<resource_type>', methods=['GET'])
def get_resource(resource_type):
    if resource_type in RESOURCES:
        return jsonify(RESOURCES[resource_type])
    return jsonify({'error': 'Resource not found'}), 404


if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug_mode = os.getenv('FLASK_DEBUG', 'true').lower() == 'true'
    host = os.getenv('HOST', '127.0.0.1' if debug_mode else '0.0.0.0')
    app.run(host=host, port=port, debug=debug_mode)
