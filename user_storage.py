import json
import logging
import os
from datetime import datetime
from pathlib import Path
from datetime import datetime
from pathlib import Path

DATA_FILE = Path(__file__).parent / "data" / "users.json"
MAX_NOTES = 20

def load():
    try:
        with open(DATA_FILE, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}
    except json.JSONDecodeError:
        broken = DATA_FILE.with_name("users.broken.json")
        os.replace(DATA_FILE, broken)
        logging.warning("Файл даних пошкоджено, збережено як %s", broken.name)
        return {}

def save(data):
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = DATA_FILE.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, DATA_FILE)

users = load()

def reload():
    global users
    users = load()

def _now():
    return datetime.now().strftime("%d.%m.%Y %H:%M")

def get_user(uid):
    return users.get(str(uid))

def ensure_user(uid, first_name):
    key = str(uid)
    if key not in users:
        users[key] = {
            "first_name": first_name,
            "joined": _now(),
            "messages": 0,
            "profile": {},
            "notes": [],
            "next_note_id": 1,
            "quiz_best": 0,
        }
        save(users)
    return users[key]

def count_message(uid, first_name):
    user = ensure_user(uid, first_name)
    user["messages"] += 1
    save(users)
    return False

def set_profile(uid, profile):
    users[str(uid)]["profile"] = profile
    save(users)

def update_quiz_score(uid, score):
    user = users[str(uid)]
    if score > user.get("quiz_best", 0):
        user["quiz_best"] = score
        save(users)

def add_note(uid, text):
    user = users[str(uid)]
    if len(user["notes"]) >= MAX_NOTES:
        return None
    note = {"id": user["next_note_id"], "text": text, "created": _now()}
    user["next_note_id"] += 1
    user["notes"].append(note)
    save(users)
    return note

def delete_note(uid, note_id):
    user = users[str(uid)]
    before = len(user["notes"])
    user["notes"] = [n for n in user["notes"] if n["id"] != note_id]
    changed = len(user["notes"]) != before
    if changed:
        save(users)
    return changed

def delete_user(uid):
    if users.pop(str(uid), None) is not None:
        save(users)


def _load_users() -> dict:
    if not DATA_FILE.exists():
        return {}
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def _save_users(users: dict) -> None:
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(users, ensure_ascii=False, indent=2), encoding="utf-8")


def user_dir(uid: int) -> Path:
    d = Path("downloads") / str(uid)
    d.mkdir(parents=True, exist_ok=True)
    return d


def add_file(uid: int, kind: str, name: str, orig: str, size: int) -> dict:
    users = _load_users()
    u = users.setdefault(str(uid), {"next_file_id": 1, "files": []})
    fid = u.get("next_file_id", 1)
    u["next_file_id"] = fid + 1
    item = {
        "id": fid,
        "kind": kind,
        "name": name,
        "orig": orig,
        "size": size,
        "saved": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    u.setdefault("files", []).append(item)
    _save_users(users)
    return item


def get_files(uid: int) -> list:
    users = _load_users()
    return users.get(str(uid), {}).get("files", [])


def get_file(uid: int, file_id: int) -> dict | None:
    for item in get_files(uid):
        if item["id"] == file_id:
            return item
    return None


def del_file(uid: int, file_id: int) -> bool:
    users = _load_users()
    files = users.get(str(uid), {}).get("files", [])
    for i, item in enumerate(files):
        if item["id"] == file_id:
            path = user_dir(uid) / item["name"]
            if path.exists():
                path.unlink()
            files.pop(i)
            _save_users(users)
            return True
    return False


def clear_files(uid: int) -> int:
    users = _load_users()
    u = users.get(str(uid))
    if not u:
        return 0
    files = u.get("files", [])
    count = len(files)
    for item in files:
        path = user_dir(uid) / item["name"]
        if path.exists():
            path.unlink()
    u["files"] = []
    _save_users(users)
    return count