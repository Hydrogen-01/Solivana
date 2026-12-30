import copy
import json
import os
import re
import threading
import uuid

CONTENT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'instance',
    'content.json',
)

_lock = threading.Lock()

DEFAULT_CONTENT = {
    "asmr_videos": [
        {
            "id": "asmr-rain-thunder",
            "title": "Heavy Rain & Thunder",
            "description": "Cozy ambient rainstorm video for deep calm, studying, or sleep.",
            "category": "Nature",
            "url": "https://www.youtube.com/embed/mPZkdNFkNps",
        },
        {
            "id": "asmr-lofi-study",
            "title": "Lo-Fi Study Ambiance",
            "description": "Soft beats and warm background atmosphere for stress-free focus.",
            "category": "Focus",
            "url": "https://www.youtube.com/embed/jfKfPfyJRdk",
        },
        {
            "id": "asmr-hearth-fire",
            "title": "Crackling Hearth Fire",
            "description": "Warm visual fireplace ambiance to soothe anxiety and unwind.",
            "category": "Cozy",
            "url": "https://www.youtube.com/embed/L_LUpnjgPso",
        },
    ],
    "podcasts": [
        {
            "id": "pod-huberman-sleep",
            "title": "Toolkit for Better Sleep & Calm",
            "description": "Science-backed habits for deeper rest, morning sunlight, and easing nighttime overthinking.",
            "category": "Sleep & Rest",
            "url": "https://www.youtube.com/embed/h2aWYjSA1Jc",
        },
        {
            "id": "pod-therapy-nutshell",
            "title": "How to Stop Overthinking & Anxiety",
            "description": "A licensed therapist breaks down practical CBT skills students can use right away.",
            "category": "Anxiety & Calm",
            "url": "https://www.youtube.com/embed/WWloIAQpMcQ",
        },
        {
            "id": "pod-student-burnout",
            "title": "Recovering from Academic Burnout",
            "description": "Grounded advice on balancing expectations, exam stress, and mental energy in college.",
            "category": "Student Life",
            "url": "https://www.youtube.com/embed/Y-8b99rGpkM",
        },
        {
            "id": "pod-self-compassion",
            "title": "Building Quiet Self-Compassion",
            "description": "Practical psychology on quieting harsh self-criticism and building emotional resilience.",
            "category": "Self-Growth",
            "url": "https://www.youtube.com/embed/IvtZBUSplr4",
        },
        {
            "id": "pod-psychiatry-talk",
            "title": "Understanding Mental Health & Therapy",
            "description": "What actually happens in therapy and how to know when to reach out to a specialist.",
            "category": "Psychiatry Talks",
            "url": "https://www.youtube.com/embed/DxIDKZHW3-E",
        },
    ],
    "ebooks": [],
    "doctors": [
        {
            "id": "doc-sinchan",
            "title": "Dr. Sinchan Das",
            "description": "Clinical Psychologist · Assistant Professor",
            "category": "Anxiety & Stress",
            "url": "tel:900706135",
        },
        {
            "id": "doc-samim",
            "title": "Mr. Samim Ali",
            "description": "Physician Assistant · Tutor",
            "category": "Initial Triage",
            "url": "tel:8648838191",
        },
        {
            "id": "doc-alok",
            "title": "Dr. Alok Chowdhury",
            "description": "HOD Psychology · Senior Consultant",
            "category": "Mood & Crisis Care",
            "url": "tel:6306492616",
        },
    ],
    "blogs": [
        {
            "id": "blog-small-wins",
            "title": "The Quiet Power of Small Wins",
            "description": "Why rebuilding confidence after a hard semester starts with tiny, repeatable steps instead of dramatic overhauls.",
            "category": "Motivation",
            "url": "https://www.nimh.nih.gov/health/topics/caring-for-your-mental-health",
        },
        {
            "id": "blog-not-behind",
            "title": "You Are Not Behind in Life",
            "description": "A gentle reminder for every student comparing their private doubts to everyone else's highlight reel.",
            "category": "Student Stories",
            "url": "https://www.who.int/news-room/fact-sheets/detail/mental-health-strengthening-our-response",
        },
        {
            "id": "blog-exam-nerves",
            "title": "Turning Exam Nerves Into Steady Focus",
            "description": "Simple evidence-based resets to calm adrenaline before entering an exam hall or presentation.",
            "category": "Anxiety & Calm",
            "url": "https://www.apa.org/topics/stress",
        },
        {
            "id": "blog-asking-help",
            "title": "How Asking for Help Changed My Semester",
            "description": "One student's honest reflection on walking into the campus counseling room for the very first time.",
            "category": "Student Stories",
            "url": "https://www.mentalhealth.org.uk/explore-mental-health/a-z-topics/stress",
        },
        {
            "id": "blog-gentle-mornings",
            "title": "Three Calm Habits Before Checking Your Phone",
            "description": "Water, daylight, and one slow breath — a realistic 5-minute morning anchor for busy days.",
            "category": "Habits",
            "url": "https://www.sleepfoundation.org/sleep-hygiene",
        },
        {
            "id": "blog-kind-inner-voice",
            "title": "Speaking to Yourself Like a Friend",
            "description": "Practical psychology on replacing harsh self-criticism with steady, realistic self-compassion.",
            "category": "Mental Health",
            "url": "https://self-compassion.org/",
        },
    ],
}

ALLOWED_SECTIONS = tuple(DEFAULT_CONTENT.keys())


def to_youtube_embed(url):
    u = (url or "").strip()
    if not u:
        return ""
    if "youtube.com/embed/" in u:
        return u
    m = re.search(r"(?:youtu\.be/|youtube\.com/watch\?v=|youtube\.com/shorts/)([A-Za-z0-9_-]{6,15})", u)
    if m:
        return f"https://www.youtube.com/embed/{m.group(1)}"
    return u


def _read_all():
    os.makedirs(os.path.dirname(CONTENT_PATH), exist_ok=True)
    if not os.path.exists(CONTENT_PATH):
        data = copy.deepcopy(DEFAULT_CONTENT)
        with open(CONTENT_PATH, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        return data
    try:
        with open(CONTENT_PATH, 'r', encoding='utf-8') as f:
            raw = json.load(f)
        merged = copy.deepcopy(DEFAULT_CONTENT)
        for k in ALLOWED_SECTIONS:
            if isinstance(raw.get(k), list):
                merged[k] = raw[k]
        return merged
    except Exception:
        return copy.deepcopy(DEFAULT_CONTENT)


def _write_all(data):
    os.makedirs(os.path.dirname(CONTENT_PATH), exist_ok=True)
    with open(CONTENT_PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)


def list_items(section):
    if section not in ALLOWED_SECTIONS:
        return []
    with _lock:
        return list(_read_all().get(section, []))


def create_item(section, payload):
    if section not in ALLOWED_SECTIONS:
        return False, "Unknown content section."
    title = str(payload.get("title", "")).strip()
    if not title:
        return False, "Title is required."
    url = str(payload.get("url", "")).strip()
    if section == "asmr_videos":
        url = to_youtube_embed(url)
        if not url:
            return False, "Video URL is required."
    item = {
        "id": uuid.uuid4().hex[:10],
        "title": title[:120],
        "description": str(payload.get("description", "")).strip()[:280],
        "category": str(payload.get("category", "General")).strip()[:40] or "General",
        "url": url,
    }
    with _lock:
        data = _read_all()
        data[section].append(item)
        _write_all(data)
    return True, item


def update_item(section, item_id, payload):
    if section not in ALLOWED_SECTIONS:
        return False, "Unknown content section."
    with _lock:
        data = _read_all()
        items = data.get(section, [])
        for idx, it in enumerate(items):
            if it.get("id") == item_id:
                if "title" in payload and str(payload["title"]).strip():
                    it["title"] = str(payload["title"]).strip()[:120]
                if "description" in payload:
                    it["description"] = str(payload["description"]).strip()[:280]
                if "category" in payload and str(payload["category"]).strip():
                    it["category"] = str(payload["category"]).strip()[:40]
                if "url" in payload and str(payload["url"]).strip():
                    u = str(payload["url"]).strip()
                    it["url"] = to_youtube_embed(u) if section == "asmr_videos" else u
                items[idx] = it
                data[section] = items
                _write_all(data)
                return True, it
    return False, "Item not found."


def delete_item(section, item_id):
    if section not in ALLOWED_SECTIONS:
        return False, "Unknown content section."
    with _lock:
        data = _read_all()
        before = len(data.get(section, []))
        data[section] = [it for it in data.get(section, []) if it.get("id") != item_id]
        if len(data[section]) == before:
            return False, "Item not found."
        _write_all(data)
    return True, "Item deleted."
