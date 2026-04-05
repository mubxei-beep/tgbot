import os
import sys
import json
import random
import logging
import asyncio
import io
import time
import sqlite3
from urllib.parse import quote
from typing import Dict, Any, List, Tuple, Optional, Set
from datetime import datetime

from srigram import Sri, filters, enums
from srigram.types import InlineKeyboardMarkup, InlineKeyboardButton
from srigram.errors import RPCError

# ================== PROXY CONFIGURATION ==================
PROXY = {
    "scheme": "socks5",
    "hostname": "127.0.0.1",
    "port": 1080,
}

# Create session directory
SESSION_DIR = "sessions"
os.makedirs(SESSION_DIR, exist_ok=True)

# ================== CONFIG ==================
BOT_TOKEN = "8596380777:AAHCR5Pnreo27za6arzdmisr2qzrHdct0Is"
API_ID = 31925139
API_HASH = "9d712abcb10aeb565e1365709446340b"

# Permanent owners (cannot be removed)
BASE_OWNER_IDS = {8526133772}

DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)

# Data files
VIDEOS_FILE = f"{DATA_DIR}/videos.json"
GROUPS_FILE = f"{DATA_DIR}/groups.json"
ADMINS_FILE = f"{DATA_DIR}/admins.json"
USERS_FILE = f"{DATA_DIR}/users.json"
VERIFIED_GROUP_FILE = f"{DATA_DIR}/verified_groups.json"
VIDEO_HISTORY_FILE = f"{DATA_DIR}/video_history.json"
CLONES_FILE = f"{DATA_DIR}/clones.json"
OWNERS_FILE = f"{DATA_DIR}/owners.json"
SETTINGS_FILE = f"{DATA_DIR}/settings.json"
WELCOME_MESSAGES_FILE = f"{DATA_DIR}/welcome_messages.json"
STARTED_FILE = f"{DATA_DIR}/started.json"
USER_STEPS_FILE = f"{DATA_DIR}/user_steps.json"
SHARE_STATUS_FILE = f"{DATA_DIR}/share_status.json"

# ====== BACKUP ======
BACKUP_CHAT_ID = -1003713004002
INSTANT_BACKUP = True
BACKUP_THROTTLE_SECONDS = 5

# ====== SHARE GATE ======
SHARE_REQUIRED = 0
SHOW_SHARE_BUTTON_ALWAYS = True
SHARE_BUTTON_PROMPT = "Join our bot and get unlimited videos!"
SHARE_BUTTON_TEXT = "📤 SHARE BOT"
SHARE_TEXT = "Check out this awesome bot for unlimited videos!"

# ====== BROADCAST TUNING ======
BROADCAST_CONCURRENCY = int(os.getenv("BROADCAST_CONCURRENCY", "20"))
BROADCAST_CHUNK_SIZE = int(os.getenv("BROADCAST_CHUNK_SIZE", "400"))

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("bot")
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# ================== DEFAULT TEXTS ==================
DEFAULT_UNLIMITED_ACCESS_TEXT = (
    "<b>𝗪𝗘𝗟𝗖𝗢𝗠𝗘 </b>\n\n"
    "👉🏻താഴെ കാണുന്ന 𝗦𝗛𝗔𝗥𝗘 𝗕𝗨𝗧𝗧𝗢𝗡  \n"
    "ക്ലിക്ക് ചെയ്‌ത്‌ 𝟱 പേർക് ഷെയർ ആകുക\n"
    "👉🏻𝗝𝗢𝗜𝗡 𝗚𝗥𝗢𝗨𝗣 ബട്ടൺ ക്ലിക്ക് ചെയ്‌ത്‌ റിക്വസ്റ്റ് ഇടുക \n\n"
    "⚠️ 𝗡𝗢𝗧𝗘 : 𝗝𝗢𝗜𝗡 𝗥𝗘𝗤𝗨𝗘𝗦𝗧 ഇട്ടാൽ മാത്രമേ വിഡിയോസ് കിട്ടുകയുള്ളു \n\n"
    "📝 കൂടുതൽ വിഡിയോസ് കിട്ടണമെകിൽ 𝗚𝗘𝗧 𝗠𝗢𝗥𝗘 𝗩𝗜𝗗𝗘𝗢𝗦 ക്ലിക്ക് ചെയുക \n\n"
    "ഈ ബോട്ടിൽ എന്നും വീഡിയോസ് വരുന്നതാണ്. ബ്ലോക്ക്‌ അടിച്ചാൽ വീഡിയോസ് കിട്ടുകയില്ല \n\n"
    "𝗘𝗡𝗝𝗢𝗬 𝗘𝗩𝗘𝗥𝗬𝗢𝗡𝗘 💋"
)

DEFAULT_JOIN_REQUEST_NOTE = ""


DEFAULT_COMPLETION_BUTTON_TEXT = "🎬 GET MORE VIDEOS"
DEFAULT_COMPLETION_BUTTON_LINK = "https://t.me/malluthundbot?start=welcome"
DEFAULT_COMPLETION_MESSAGE = "✅ Congratulations! You have completed all steps and unlocked unlimited access."
DEFAULT_WELCOME_MESSAGE = "👋 Hello {name}!\n\nWelcome! Start by joining groups to unlock more videos."

# Custom caption for all steps (1-4)
CUSTOM_VIDEO_CAPTION = (
    "𝐄𝐧𝐣𝐨𝐲!!\n\n"
    "👉🏻𝗱𝗮𝗶𝗹𝘆 വിഡിയോസ് 𝘂𝗽𝗹𝗼𝗮𝗱 ചെയ്യുന്നതാണ് \n"
    "⚠️𝗯𝗼𝘁 𝗯𝗹𝗼𝗰𝗸 അടിച്ചാൽ വിഡിയോസ് കിട്ടുന്നതല്ല \n\n"
    "കൂടുതൽ വിഡിയോസിനായി 𝗚𝗘𝗧 𝗠𝗢𝗥𝗘 𝗩𝗜𝗗𝗘𝗢𝗦 ബട്ടൺ ക്ലിക്ക് ചെയ്യുക 👇"
)

# ================== STORAGE HELPERS ==================
def load_json(path: str, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default

def save_json(path: str, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

# Load all data
videos: List[Dict[str, Any]] = load_json(VIDEOS_FILE, [])
groups: Dict[str, Dict[str, Any]] = load_json(GROUPS_FILE, {})

admins_data = load_json(ADMINS_FILE, {"admins": []})
admins_list: List[int] = [int(x) for x in admins_data.get("admins", []) if x]

users_data = load_json(USERS_FILE, {"users": []})
all_users: Set[int] = {int(x) for x in users_data.get("users", []) if x}

# Create the bot app (only once)
app = Sri(
    "main_bot",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN,
    signature="Sri",
    in_memory=True,
    workdir=SESSION_DIR,
    proxy=PROXY
)

verified_groups_data = load_json(VERIFIED_GROUP_FILE, {"users": {}})
verified_users_groups: Dict[str, List[int]] = verified_groups_data.get("users", {})

video_history_data = load_json(VIDEO_HISTORY_FILE, {"users": {}})
video_history_users: Dict[str, List[str]] = video_history_data.get("users", {})

clones_data = load_json(CLONES_FILE, {"tokens": []})
clone_tokens: List[str] = [t for t in clones_data.get("tokens", []) if isinstance(t, str) and t.strip()]

owners_data = load_json(OWNERS_FILE, {"owners": []})
extra_owner_ids: Set[int] = {int(x) for x in owners_data.get("owners", []) if x}

settings_data = load_json(SETTINGS_FILE, {})
welcome_messages_data = load_json(WELCOME_MESSAGES_FILE, {"welcome_messages": []})
started_data = load_json(STARTED_FILE, {"users": {}})
user_steps_data = load_json(USER_STEPS_FILE, {"users": {}})
share_status_data = load_json(SHARE_STATUS_FILE, {"users": {}})

# ================== BACKUP GLOBALS ==================
_last_backup_ts = 0.0
_pending_backup_task: Optional[asyncio.Task] = None

# ================== DUPLICATE MESSAGE PREVENTION ==================
_processing_messages: Set[str] = set()

# ================== SHARE STATUS HELPERS ==================
def get_share_completed(user_id: int, step: int) -> bool:
    shares = share_status_data.get("users", {}).get(str(user_id), {})
    return shares.get(str(step), False)

def set_share_completed(user_id: int, step: int, completed: bool = True):
    if "users" not in share_status_data:
        share_status_data["users"] = {}
    if str(user_id) not in share_status_data["users"]:
        share_status_data["users"][str(user_id)] = {}
    share_status_data["users"][str(user_id)][str(step)] = completed
    save_json(SHARE_STATUS_FILE, share_status_data)
    schedule_backup_changed("share_status")

def reset_share_status(user_id: int):
    if str(user_id) in share_status_data.get("users", {}):
        share_status_data["users"][str(user_id)] = {}
        save_json(SHARE_STATUS_FILE, share_status_data)
        schedule_backup_changed("share_status")

# ================== USER STEP HELPERS ==================
def get_user_step(user_id: int) -> int:
    steps = user_steps_data.get("users", {})
    return steps.get(str(user_id), 0)

def set_user_step(user_id: int, step: int):
    if "users" not in user_steps_data:
        user_steps_data["users"] = {}
    user_steps_data["users"][str(user_id)] = step
    save_json(USER_STEPS_FILE, user_steps_data)
    schedule_backup_changed("user_steps")

def increment_user_step(user_id: int) -> int:
    current = get_user_step(user_id)
    new_step = current + 1
    set_user_step(user_id, new_step)
    return new_step

def reset_user_step(user_id: int):
    set_user_step(user_id, 0)
    reset_share_status(user_id)

# ================== SETTINGS HELPERS ==================
def get_setting(key: str, default=None):
    return settings_data.get(key, default)

def set_setting(key: str, value):
    settings_data[key] = value
    save_json(SETTINGS_FILE, settings_data)
    schedule_backup_changed("settings")

def get_unlimited_access_text(step: int = 1) -> str:
    text = get_setting("unlimited_access_text", DEFAULT_UNLIMITED_ACCESS_TEXT)
    return text.format(step=step)

def get_join_request_note() -> str:
    return get_setting("join_request_note", DEFAULT_JOIN_REQUEST_NOTE)

def get_completion_message() -> str:
    return get_setting("completion_message", DEFAULT_COMPLETION_MESSAGE)

def set_completion_message(message: str):
    set_setting("completion_message", message)

def get_completion_button_text() -> str:
    return get_setting("completion_button_text", DEFAULT_COMPLETION_BUTTON_TEXT)

def set_completion_button_text(text: str):
    set_setting("completion_button_text", text)

def get_completion_button_link() -> str:
    return get_setting("completion_button_link", DEFAULT_COMPLETION_BUTTON_LINK)

def set_completion_button_link(link: str):
    set_setting("completion_button_link", link)

def get_welcome_messages() -> List[str]:
    return welcome_messages_data.get("welcome_messages", [])

def add_welcome_message(message: str):
    messages = get_welcome_messages()
    messages.append(message)
    welcome_messages_data["welcome_messages"] = messages
    save_json(WELCOME_MESSAGES_FILE, welcome_messages_data)
    schedule_backup_changed("welcome_messages")

def remove_welcome_message(index: int):
    messages = get_welcome_messages()
    if 0 <= index < len(messages):
        messages.pop(index)
        welcome_messages_data["welcome_messages"] = messages
        save_json(WELCOME_MESSAGES_FILE, welcome_messages_data)
        schedule_backup_changed("welcome_messages")
        return True
    return False

def get_random_welcome_message(user_name: str = "") -> str:
    messages = get_welcome_messages()
    if messages:
        message = random.choice(messages)
        return message.format(name=user_name) if "{name}" in message else message
    return DEFAULT_WELCOME_MESSAGE.format(name=user_name)

# ================== START TRACKING HELPERS ==================
def has_seen_start(user_id: int) -> bool:
    return str(user_id) in started_data.get("users", {})

def set_seen_start(user_id: int):
    if "users" not in started_data:
        started_data["users"] = {}
    started_data["users"][str(user_id)] = True
    save_json(STARTED_FILE, started_data)

# ================== SHARE BUTTON HELPER ==================
def build_share_url(bot_username: str, custom_text: str = None) -> str:
    share_text = custom_text or SHARE_TEXT
    url_part = f"https://t.me/{bot_username} {share_text}"
    return f"https://t.me/share/url?url={quote(url_part)}"

def add_share_button_to_keyboard(keyboard: List[List[InlineKeyboardButton]], bot_username: str) -> List[List[InlineKeyboardButton]]:
    if SHOW_SHARE_BUTTON_ALWAYS:
        share_link = build_share_url(bot_username, SHARE_BUTTON_PROMPT)
        keyboard.insert(0, [InlineKeyboardButton(SHARE_BUTTON_TEXT, url=share_link, style="success")])
    return keyboard

# ================== ACCESS HELPERS ==================
def owners_set() -> Set[int]:
    return set(BASE_OWNER_IDS) | set(extra_owner_ids)

def is_owner(uid: int) -> bool:
    return uid in owners_set()

def is_admin_user_id(uid: int) -> bool:
    return (uid in owners_set()) or (uid in admins_list)

def is_admin(message) -> bool:
    u = message.from_user
    return bool(u and is_admin_user_id(u.id))

def _group_sort_key(item: Tuple[str, Dict[str, Any]]) -> Tuple[int, int]:
    _, g = item
    title = str(g.get("title", "")).strip()
    if title.isdigit():
        return (0, int(title))
    return (1, 0)

def group_keys_sorted() -> List[str]:
    return [k for k, _ in sorted(groups.items(), key=_group_sort_key)]

def group_list_sorted() -> List[Dict[str, Any]]:
    return [groups[k] for k in group_keys_sorted()]

def get_group_by_step(step: int) -> Optional[Dict[str, Any]]:
    gl = group_list_sorted()
    if step-1 < len(gl):
        return gl[step-1]
    return None

def user_verified_set(user_id: int) -> Set[int]:
    arr = verified_users_groups.get(str(user_id), [])
    return {int(x) for x in arr}

# ================== SAVE HELPERS ==================
def schedule_backup_changed(reason: str = "change"):
    global _pending_backup_task

    if not INSTANT_BACKUP or not BACKUP_CHAT_ID:
        return
    if app is None:
        return

    async def _run():
        global _last_backup_ts
        now = time.time()
        wait = (_last_backup_ts + BACKUP_THROTTLE_SECONDS) - now
        if wait > 0:
            await asyncio.sleep(wait)
        try:
            await do_backup(app, reason=f"instant-{reason}")
        except Exception:
            logger.exception("Instant backup failed")
        _last_backup_ts = time.time()

    if _pending_backup_task and not _pending_backup_task.done():
        return
    _pending_backup_task = asyncio.create_task(_run())

def save_owners():
    save_json(OWNERS_FILE, {"owners": sorted(list(extra_owner_ids))})
    schedule_backup_changed("owners")

def save_admins():
    save_json(ADMINS_FILE, {"admins": sorted(list(set(admins_list)))})
    schedule_backup_changed("admins")

def save_users():
    save_json(USERS_FILE, {"users": sorted(list(all_users))})
    schedule_backup_changed("users")

def save_verified_groups():
    save_json(VERIFIED_GROUP_FILE, {"users": verified_users_groups})
    schedule_backup_changed("verified")

def save_video_history():
    save_json(VIDEO_HISTORY_FILE, {"users": video_history_users})
    schedule_backup_changed("history")

def save_clones():
    global clone_tokens
    seen = set()
    cleaned: List[str] = []
    for t in clone_tokens:
        t = (t or "").strip()
        if not t or t in seen:
            continue
        seen.add(t)
        cleaned.append(t)
    clone_tokens = cleaned
    save_json(CLONES_FILE, {"tokens": clone_tokens})
    schedule_backup_changed("clones")

def add_user(user_id: int):
    if user_id not in all_users:
        all_users.add(user_id)
        save_users()

def remove_user(user_id: int):
    if user_id in all_users:
        all_users.discard(user_id)
        save_users()

def add_user_verified_group(user_id: int, chat_id: int):
    s = user_verified_set(user_id)
    s.add(int(chat_id))
    verified_users_groups[str(user_id)] = sorted(list(s))
    save_verified_groups()

def user_video_history(user_id: int) -> Set[str]:
    arr = video_history_users.get(str(user_id), [])
    return set(arr)

def add_user_video_history(user_id: int, file_id: str):
    s = user_video_history(user_id)
    s.add(file_id)
    video_history_users[str(user_id)] = list(s)
    save_video_history()

def reset_user_video_history(user_id: int):
    video_history_users[str(user_id)] = []
    save_video_history()

# ================== VIDEO MANAGEMENT ==================
def add_video(file_id: str, caption: str = None) -> bool:
    if not file_id:
        return False

    video_data = {
        "file_id": file_id,
        "caption": caption or "💋 Enjoy!",
        "added_at": datetime.now().isoformat()
    }
    videos.append(video_data)
    save_json(VIDEOS_FILE, videos)
    schedule_backup_changed("videos")
    return True

def remove_video(index: int) -> bool:
    if 1 <= index <= len(videos):
        videos.pop(index - 1)
        save_json(VIDEOS_FILE, videos)
        schedule_backup_changed("videos")
        return True
    return False

def pick_non_repeated_video(user_id: int) -> Optional[Dict[str, Any]]:
    if not videos:
        return None

    seen = user_video_history(user_id)
    available = [v for v in videos if v.get("file_id") not in seen]

    # Only reset if user has seen ALL videos AND has completed all steps
    # This prevents early resets that would cause videos to repeat
    user_step = get_user_step(user_id)
    if not available and user_step >= 4:
        # User has completed all steps, safe to reset
        reset_user_video_history(user_id)
        available = videos[:]
    elif not available:
        # User still has steps to complete but ran out of new videos
        # Return None to indicate no new videos available
        return None

    return random.choice(available) if available else None

# ================== BACKUP PAYLOAD ==================
def build_backup_payload() -> Dict[str, Any]:
    return {
        "schema": 3,
        "ts": int(time.time()),
        "videos": videos,
        "groups": groups,
        "admins": {"admins": admins_list},
        "users": {"users": sorted(list(all_users))},
        "verified_groups": {"users": verified_users_groups},
        "video_history": {"users": video_history_users},
        "clones": {"tokens": clone_tokens},
        "owners": {"extra": sorted(list(extra_owner_ids))},
        "settings": settings_data,
        "welcome_messages": welcome_messages_data,
        "started": started_data,
        "user_steps": user_steps_data,
        "share_status": share_status_data,
    }

def apply_backup_payload(payload: Dict[str, Any]):
    global videos, groups, admins_list, all_users, verified_users_groups
    global video_history_users, clone_tokens, settings_data, welcome_messages_data, started_data, user_steps_data, share_status_data

    videos = payload.get("videos", []) or []
    groups = payload.get("groups", {}) or {}

    admins_raw = payload.get("admins", {}).get("admins", []) or []
    admins_list = [int(x) for x in admins_raw if x]

    users_raw = payload.get("users", {}).get("users", []) or []
    all_users = {int(x) for x in users_raw if x}

    verified_users_groups = payload.get("verified_groups", {}).get("users", {}) or {}
    video_history_users = payload.get("video_history", {}).get("users", {}) or {}

    clone_tokens = [
        t for t in (payload.get("clones", {}) or {}).get("tokens", [])
        if isinstance(t, str) and t.strip()
    ]

    extras = (payload.get("owners", {}) or {}).get("extra", []) or []
    extra_owner_ids.clear()
    extra_owner_ids.update(int(x) for x in extras if x)

    settings_data = payload.get("settings", {})
    welcome_messages_data = payload.get("welcome_messages", {"welcome_messages": []})
    started_data = payload.get("started", {"users": {}}) or {"users": {}}
    user_steps_data = payload.get("user_steps", {"users": {}})
    share_status_data = payload.get("share_status", {"users": {}})

    save_json(VIDEOS_FILE, videos)
    save_json(GROUPS_FILE, groups)
    save_admins()
    save_users()
    save_verified_groups()
    save_video_history()
    save_clones()
    save_owners()
    save_json(SETTINGS_FILE, settings_data)
    save_json(WELCOME_MESSAGES_FILE, welcome_messages_data)
    save_json(STARTED_FILE, started_data)
    save_json(USER_STEPS_FILE, user_steps_data)
    save_json(SHARE_STATUS_FILE, share_status_data)

async def do_backup(bot, reason: str = "manual") -> Tuple[bool, str]:
    if not BACKUP_CHAT_ID:
        return False, "BACKUP_CHAT_ID is not set."

    payload = build_backup_payload()
    raw = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")

    bio = io.BytesIO(raw)
    bio.name = f"backup_{payload['ts']}.json"

    try:
        await bot.send_document(
            chat_id=BACKUP_CHAT_ID,
            document=bio,
            caption=f"📦 BOT BACKUP ({reason})\nTS: {payload['ts']}\nUsers: {len(all_users)}\nVideos: {len(videos)}",
        )
        return True, "✅ Backup saved to backup chat."
    except Exception as e:
        return False, f"❌ Backup failed: {e}"

# ================== VIDEO SENDER ==================
async def send_video_with_more_button(user_id: int, bot, step: int = 1):
    add_user(user_id)

    v = pick_non_repeated_video(user_id)
    if not v:
        await bot.send_message(chat_id=user_id, text="No videos available. Please contact admin.")
        return

    file_id = v["file_id"]
    add_user_video_history(user_id, file_id)  # This marks video as seen

    bot_username = (await bot.get_me()).username

    if step == 4:
        completion_message = get_completion_message()
        button_text = get_completion_button_text()
        button_link = get_completion_button_link()

        keyboard = [[InlineKeyboardButton(button_text, url=button_link, style="primary")]]
        keyboard = add_share_button_to_keyboard(keyboard, bot_username)

        # Custom caption for step 4 as well
        custom_caption = (
            f"{v.get('caption', '💋 Enjoy!')}\n\n"
            f"<b>Step {step}/4 Completed!</b>\n\n"
            f"{CUSTOM_VIDEO_CAPTION}"
        )

        await bot.send_video(
            chat_id=user_id,
            video=file_id,
            caption=custom_caption,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode=enums.ParseMode.HTML
        )
    else:
        next_step = step + 1
        button_text = "🎬 GET MORE VIDEOS"

        keyboard = [[InlineKeyboardButton(button_text, callback_data=f"next_step_{next_step}", style="primary")]]
        keyboard = add_share_button_to_keyboard(keyboard, bot_username)

        # Custom caption for all steps (1, 2, 3)
        custom_caption = (
            f"{v.get('caption', '💋 Enjoy!')}\n\n"
            f"<b>Step {step}/4 Completed!</b>\n\n"
            f"{CUSTOM_VIDEO_CAPTION}"
        )

        await bot.send_video(
            chat_id=user_id,
            video=file_id,
            caption=custom_caption,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode=enums.ParseMode.HTML
        )

# ================== JOIN REQUEST HANDLER ==================
@app.on_chat_join_request()
async def on_join_request(client, request):
    if not request:
        return

    user_id = request.from_user.id
    chat_id = request.chat.id

    add_user(user_id)
    
    # Check if user already verified this group
    verified_groups = user_verified_set(user_id)
    if chat_id in verified_groups:
        # User already verified this group, ignore
        return
        
    add_user_verified_group(user_id, chat_id)

    current_step = get_user_step(user_id)

    for step in range(1, 5):
        group = get_group_by_step(step)
        if group and group.get("chat_id") == chat_id:
            # Only update step if it's greater than current step
            if current_step < step:
                set_user_step(user_id, step)
                logger.info(f"User {user_id} completed step {step} via join request")
                await send_video_with_more_button(user_id, client, step)
            break

# ================== UI FUNCTIONS ==================
async def show_unlimited_ui(client, message, join_link: str, step: int, edit: bool = False, welcome_text: Optional[str] = None):
    bot_username = (await client.get_me()).username
    access_text = get_unlimited_access_text(step)
    join_note = get_join_request_note()

    style = "danger" if step == 1 else "success"
    keyboard = [
        [InlineKeyboardButton(f"📢 JOIN GROUP", url=join_link, style="danger")],
    ]
    keyboard = add_share_button_to_keyboard(keyboard, bot_username)

    markup = InlineKeyboardMarkup(keyboard)
    if welcome_text:
        text = welcome_text
    else:
        text = f"{access_text}\n\n{join_note}" if join_note else access_text

    if edit:
        if hasattr(message, 'edit_message_text'):
            await message.edit_message_text(text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
            return
        if hasattr(message, 'message') and message.message is not None and hasattr(message.message, 'edit_message_text'):
            await message.message.edit_message_text(text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
            return

    if hasattr(message, 'reply_text'):
        await message.reply_text(text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
    elif hasattr(message, 'message') and message.message is not None and hasattr(message.message, 'reply_text'):
        await message.message.reply_text(text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
    else:
        raise RuntimeError("Unable to send or edit unlimited UI message")

# ================== USER COMMANDS ==================
@app.on_message(filters.command("start") & filters.private)
async def start_command(client, message):
    msg_id = f"{message.chat.id}_{message.id}"
    
    if msg_id in _processing_messages:
        return
    
    _processing_messages.add(msg_id)
    
    try:
        user_id = message.from_user.id
        user_name = message.from_user.first_name or "User"
        add_user(user_id)

        current_step = get_user_step(user_id)

        if current_step == 0:
            step = 1
            g = get_group_by_step(step)
            if g:
                join_link = g.get("link", "#")
                welcome_text = None
                if not has_seen_start(user_id):
                    welcome_text = get_random_welcome_message(user_name)
                    set_seen_start(user_id)
                await show_unlimited_ui(client, message, join_link, step, edit=False, welcome_text=welcome_text)
            else:
                await message.reply_text("❌ No groups configured. Please contact admin.")
        elif current_step <= 4:
            await send_video_with_more_button(user_id, client, current_step)
        else:
            completion_message = get_completion_message()
            button_text = get_completion_button_text()
            button_link = get_completion_button_link()
            bot_username = (await client.get_me()).username

            keyboard = [[InlineKeyboardButton(button_text, url=button_link, style="primary")]]
            keyboard = add_share_button_to_keyboard(keyboard, bot_username)

            await message.reply_text(
                completion_message + "\n\n📱 Share this bot with friends to get even more videos!",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode=enums.ParseMode.HTML
            )
    finally:
        _processing_messages.discard(msg_id)

@app.on_callback_query(filters.regex("^next_step_\\d+$"))
async def next_step_callback(client, callback_query):
    msg_id = f"callback_{callback_query.id}"
    
    if msg_id in _processing_messages:
        await callback_query.answer("⏳ Processing...", show_alert=False)
        return
    
    _processing_messages.add(msg_id)
    
    try:
        data = callback_query.data

        if data.startswith("next_step_"):
            step = int(data.split("_")[2])
            user_id = callback_query.from_user.id

            await callback_query.answer(f"🔓 Unlocking Step {step}...")

            g = get_group_by_step(step)
            if g:
                join_link = g.get("link", "#")
                await show_unlimited_ui(client, callback_query, join_link, step, edit=True)
            else:
                await callback_query.message.reply_text("❌ Group not configured for this step.")
    finally:
        _processing_messages.discard(msg_id)

@app.on_callback_query(filters.regex("^share_verified_\\d+$"))
async def share_verified(client, callback_query):
    msg_id = f"share_{callback_query.id}"
    
    if msg_id in _processing_messages:
        await callback_query.answer("⏳ Processing...", show_alert=False)
        return
    
    _processing_messages.add(msg_id)
    
    try:
        data = callback_query.data

        if data.startswith("share_verified_"):
            step = int(data.split("_")[2])
            uid = callback_query.from_user.id

            set_share_completed(uid, step, True)
            await callback_query.answer("✅ Thanks for sharing!", show_alert=True)

            g = get_group_by_step(step)
            if g:
                join_link = g.get("link", "#")
                await show_unlimited_ui(client, callback_query, join_link, step, edit=True)
            else:
                await callback_query.message.reply_text("❌ Group not configured for this step.")
    finally:
        _processing_messages.discard(msg_id)

# ================== ADMIN COMMANDS ==================
@app.on_message(filters.command("admin") & filters.private)
async def admin_cmd(client, message):
    if not is_admin(message):
        return

    text = (
        "🛠 <b>ADMIN PANEL</b>\n\n"
        f"👥 Users: {len(all_users)}\n"
        f"🎥 Videos: {len(videos)}\n"
        f"📢 Groups: {len(groups)} (4 steps max)\n"
        f"🤖 Clones: {len(clone_tokens)}\n\n"
        "<b>📝 Commands:</b>\n"
        "• /addgroup (run inside group)\n"
        "• /listgroups\n"
        "• /removegroup &lt;number&gt;\n"
        "• /resetuser &lt;user_id&gt;\n"
        "• /setcompletion &lt;message&gt;\n"
        "• /setcompletionbutton &lt;text&gt; | &lt;link&gt;\n"
        "• /showcompletion\n\n"
        "<b>🎬 Video Management:</b>\n"
        "• Send video to save\n"
        "• /videos\n"
        "• /addvideo (reply to video)\n"
        "• /removevideo &lt;number&gt;\n\n"
        "<b>📢 Broadcast:</b>\n"
        "• /broadcast your message\n"
        "• Reply to message + /broadcast\n\n"
        "<b>📝 Settings:</b>\n"
        "• /setwelcome &lt;message&gt;\n"
        "• /listwelcome\n"
        "• /removewelcome &lt;number&gt;\n"
        "• /setunlimitedtext &lt;text&gt;\n"
        "• /setjoinnotetext &lt;text&gt;\n\n"
        "<b>💾 Backup:</b>\n"
        "• /backup\n\n"
        "<b>🧹 Clean Data:</b>\n"
        "• /cleanall (Owner only)\n\n"
        "<b>👑 Owner-only:</b>\n"
        "• /addadmin &lt;id&gt;\n"
        "• /removeadmin &lt;id&gt;\n"
        "• /listadmins\n"
        "• /addowner &lt;id&gt;\n"
        "• /removeowner &lt;id&gt;\n"
        "• /listowners\n"
        "• /restore (reply to backup)\n"
        "• /addclone &lt;token&gt;\n"
        "• /listclones\n"
        "• /removeclone &lt;number&gt;"
    )
    await message.reply_text(text, parse_mode=enums.ParseMode.HTML)

@app.on_message(filters.command("resetuser") & filters.private)
async def resetuser_cmd(client, message):
    if not is_admin(message):
        return

    args = message.text.split()
    if len(args) < 2:
        await message.reply_text("Usage: /resetuser <user_id>")
        return

    try:
        user_id = int(args[1])
        reset_user_step(user_id)
        await message.reply_text(f"✅ User {user_id} progress reset to step 0")
    except ValueError:
        await message.reply_text("❌ Invalid user ID")

@app.on_message(filters.command("setcompletion") & filters.private)
async def setcompletion_cmd(client, message):
    if not is_admin(message):
        return

    args = message.text.split()
    if len(args) < 2:
        await message.reply_text("Usage: /setcompletion <message>")
        return

    msg_text = " ".join(args[1:])
    set_completion_message(msg_text)
    await message.reply_text("✅ Completion message updated!")

@app.on_message(filters.command("setcompletionbutton") & filters.private)
async def setcompletionbutton_cmd(client, message):
    if not is_admin(message):
        return

    args = message.text.split()
    if len(args) < 2:
        await message.reply_text("Usage: /setcompletionbutton <text> | <link>")
        return

    text = " ".join(args[1:])
    if "|" not in text:
        await message.reply_text("❌ Please use format: button text | link")
        return

    button_text, button_link = text.split("|", 1)
    button_text = button_text.strip()
    button_link = button_link.strip()

    if not button_text or not button_link:
        await message.reply_text("❌ Both button text and link are required!")
        return

    set_completion_button_text(button_text)
    set_completion_button_link(button_link)
    await message.reply_text(f"✅ Completion button updated!\n\nText: {button_text}\nLink: {button_link}")

@app.on_message(filters.command("showcompletion") & filters.private)
async def showcompletion_cmd(client, message):
    if not is_admin(message):
        return

    msg_text = get_completion_message()
    button_text = get_completion_button_text()
    button_link = get_completion_button_link()

    await message.reply_text(
        f"📌 <b>Current Completion Settings</b>\n\n"
        f"🔘 <b>Button Text:</b> {button_text}\n"
        f"🔗 <b>Button Link:</b> {button_link}\n\n"
        f"📝 <b>Message:</b>\n{msg_text}\n\n"
        f"Use /setcompletion to update message\n"
        f"Use /setcompletionbutton to update button",
        parse_mode=enums.ParseMode.HTML
    )

# ================== VIDEO MANAGEMENT COMMANDS ==================
@app.on_message(filters.command("addvideo") & filters.private)
async def addvideo_cmd(client, message):
    if not is_admin(message):
        return

    if not message.reply_to_message or not message.reply_to_message.video:
        await message.reply_text("❌ Reply to a video with /addvideo [caption]")
        return

    args = message.text.split()
    caption = " ".join(args[1:]) if len(args) > 1 else None
    file_id = message.reply_to_message.video.file_id

    if add_video(file_id, caption):
        await message.reply_text(f"✅ Video added! Total: {len(videos)}")
    else:
        await message.reply_text("❌ Failed to add video")

@app.on_message(filters.command("videos") & filters.private)
async def videos_cmd(client, message):
    if not is_admin(message):
        return

    if not videos:
        await message.reply_text("❌ No videos found.")
        return

    lines = ["🎥 VIDEO LIST:\n"]
    for i, video in enumerate(videos, 1):
        caption = video.get("caption", "No caption")[:30]
        lines.append(f"{i}. {caption}...")

    lines.append("\nUse: /removevideo <number>")
    await message.reply_text("\n".join(lines))

@app.on_message(filters.command("removevideo") & filters.private)
async def removevideo_cmd(client, message):
    if not is_admin(message):
        return

    args = message.text.split()
    if len(args) < 2:
        await message.reply_text("Usage: /removevideo <number>")
        return

    try:
        idx = int(args[1])
    except ValueError:
        await message.reply_text("❌ Invalid number.")
        return

    if remove_video(idx):
        await message.reply_text(f"✅ Video removed! Total: {len(videos)}")
    else:
        await message.reply_text("❌ Invalid video number.")

# ================== WELCOME MESSAGE COMMANDS ==================
@app.on_message(filters.command("setwelcome") & filters.private)
async def setwelcome_cmd(client, message):
    if not is_admin(message):
        return

    args = message.text.split()
    if len(args) < 2:
        await message.reply_text("Usage: /setwelcome <message>")
        return

    msg_text = " ".join(args[1:])
    add_welcome_message(msg_text)
    await message.reply_text(f"✅ Welcome message added! Total: {len(get_welcome_messages())}")

@app.on_message(filters.command("listwelcome") & filters.private)
async def listwelcome_cmd(client, message):
    if not is_admin(message):
        return

    messages = get_welcome_messages()
    if not messages:
        await message.reply_text("❌ No welcome messages found.")
        return

    lines = ["📝 WELCOME MESSAGES:\n"]
    for i, msg in enumerate(messages, 1):
        lines.append(f"{i}. {msg[:50]}...")

    lines.append("\nUse: /removewelcome <number>")
    await message.reply_text("\n".join(lines))

@app.on_message(filters.command("removewelcome") & filters.private)
async def removewelcome_cmd(client, message):
    if not is_admin(message):
        return

    args = message.text.split()
    if len(args) < 2:
        await message.reply_text("Usage: /removewelcome <number>")
        return

    try:
        idx = int(args[1]) - 1
    except ValueError:
        await message.reply_text("❌ Invalid number.")
        return

    if remove_welcome_message(idx):
        await message.reply_text("✅ Welcome message removed!")
    else:
        await message.reply_text("❌ Invalid message number.")

# ================== TEXT SETTINGS COMMANDS ==================
@app.on_message(filters.command("setunlimitedtext") & filters.private)
async def setunlimitedtext_cmd(client, message):
    if not is_admin(message):
        return

    args = message.text.split()
    if len(args) < 2:
        await message.reply_text("Usage: /setunlimitedtext <text>")
        return

    text = " ".join(args[1:])
    set_setting("unlimited_access_text", text)
    await message.reply_text("✅ Unlimited access text updated!")

@app.on_message(filters.command("setjoinnotetext") & filters.private)
async def setjoinnotetext_cmd(client, message):
    if not is_admin(message):
        return

    args = message.text.split()
    if len(args) < 2:
        await message.reply_text("Usage: /setjoinnotetext <text>")
        return

    text = " ".join(args[1:])
    set_setting("join_request_note", text)
    await message.reply_text("✅ Join request note updated!")

# ================== GROUP MANAGEMENT COMMANDS ==================
@app.on_message(filters.command("addgroup") & filters.group)
async def addgroup_cmd(client, message):
    if not is_admin(message):
        return

    chat = message.chat
    try:
        invite = await client.create_chat_invite_link(
            chat_id=chat.id,
            creates_join_request=True,
            name="Bot Join Request Link"
        )
        groups[str(chat.id)] = {
            "chat_id": chat.id,
            "link": invite.invite_link,
            "title": chat.title or "Unnamed Group",
        }
        save_json(GROUPS_FILE, groups)
        schedule_backup_changed("groups")

        current_count = len(groups)
        await message.reply_text(
            f"✅ Group added with JOIN REQUEST link.\n"
            f"📊 Total groups: {current_count}/4\n"
            f"{'⚠️ You can add up to 4 groups for 4 steps' if current_count >= 4 else '✅ You can add more groups for remaining steps'}"
        )
    except RPCError as e:
        await message.reply_text(f"❌ Failed: {e}")

@app.on_message(filters.command("listgroups") & filters.private)
async def listgroups_cmd(client, message):
    if not is_admin(message):
        return

    if not groups:
        await message.reply_text("❌ No groups added.")
        return

    changed = False
    lines = ["📢 ADDED GROUPS (4 steps max)\n"]
    for i, key in enumerate(group_keys_sorted(), start=1):
        g = groups[key]
        chat_id = g.get("chat_id")
        title = g.get("title")
        if (not title) and chat_id:
            try:
                chat_obj = await client.get_chat(chat_id)
                title = chat_obj.title or "Unnamed Group"
                g["title"] = title
                changed = True
            except Exception:
                title = "Unknown Group"
        lines.append(f"Step {i}. {title}  ({chat_id})")

    if changed:
        save_json(GROUPS_FILE, groups)
        schedule_backup_changed("groups")

    lines.append("\nUse: /removegroup <number>")
    await message.reply_text("\n".join(lines))

@app.on_message(filters.command("removegroup") & filters.private)
async def removegroup_cmd(client, message):
    if not is_admin(message):
        return

    args = message.text.split()
    if len(args) < 2:
        await message.reply_text("Usage: /removegroup <number>")
        return

    try:
        idx = int(args[1]) - 1
    except ValueError:
        await message.reply_text("❌ Invalid number.")
        return

    keys = group_keys_sorted()
    if idx < 0 or idx >= len(keys):
        await message.reply_text("❌ Group number not found.")
        return

    removed_key = keys[idx]
    removed_group = groups.pop(removed_key)
    save_json(GROUPS_FILE, groups)

    removed_chat_id = int(removed_group.get("chat_id"))

    for uid in list(verified_users_groups.keys()):
        arr = set(verified_users_groups.get(uid, []))
        if removed_chat_id in arr:
            arr.remove(removed_chat_id)
            verified_users_groups[uid] = sorted(list(arr))
    save_verified_groups()

    schedule_backup_changed("groups")
    await message.reply_text(f"✅ Group removed: {removed_chat_id}")

# ================== BROADCAST HELPERS ==================
def _parse_broadcast_buttons(raw: str) -> Optional[InlineKeyboardMarkup]:
    raw = (raw or "").strip()
    if not raw:
        return None

    rows: List[List[InlineKeyboardButton]] = []
    for part in raw.split(";"):
        part = part.strip()
        if not part:
            continue
        if "=" in part:
            txt, url = part.split("=", 1)
        elif "|" in part:
            txt, url = part.split("|", 1)
        else:
            continue
        txt = txt.strip()
        url = url.strip()
        if not (txt and url):
            continue
        rows.append([InlineKeyboardButton(txt, url=url, style="primary")])
    
    return InlineKeyboardMarkup(rows) if rows else None

async def _broadcast_to_all_users(client, send_one, *, chunk_size: int = BROADCAST_CHUNK_SIZE, concurrency: int = BROADCAST_CONCURRENCY) -> Tuple[int, int]:
    uids = list(all_users)
    if not uids:
        return 0, 0

    sem = asyncio.Semaphore(max(1, concurrency))
    lock = asyncio.Lock()
    sent = 0
    failed = 0

    async def worker(uid: int):
        nonlocal sent, failed
        async with sem:
            try:
                await send_one(uid)
                async with lock:
                    sent += 1
            except Exception:
                async with lock:
                    failed += 1

    for i in range(0, len(uids), max(1, chunk_size)):
        chunk = uids[i : i + max(1, chunk_size)]
        await asyncio.gather(*(worker(uid) for uid in chunk))
        await asyncio.sleep(0)

    return sent, failed

@app.on_message(filters.command("broadcast") & filters.private)
async def broadcast_cmd(client, message):
    if not is_admin(message):
        return

    add_user(message.from_user.id)

    if message.reply_to_message:
        src = message.reply_to_message
        await message.reply_text(f"📣 Broadcasting to {len(all_users)} users...")
        
        async def send_one(uid: int):
            if src.text:
                return await client.send_message(uid, src.text, parse_mode=src.parse_mode)
            elif src.video:
                return await client.send_video(uid, src.video.file_id, caption=src.caption, parse_mode=src.parse_mode)
            elif src.photo:
                return await client.send_photo(uid, src.photo.file_id, caption=src.caption, parse_mode=src.parse_mode)
            elif src.document:
                return await client.send_document(uid, src.document.file_id, caption=src.caption)
        
        sent, failed = await _broadcast_to_all_users(client, send_one)
        await message.reply_text(f"✅ Done! Sent: {sent}, Failed: {failed}")
        return

    text_msg = message.text or ""
    parts = text_msg.split(" ", 1)
    if len(parts) < 2 or not parts[1].strip():
        await message.reply_text(
            "Usage:\n"
            "/broadcast your message\n"
            "/broadcast your message || Button1=https://example.com; Button2=https://t.me/...\n"
            "Or reply to a message and type /broadcast"
        )
        return

    payload = parts[1].strip()

    msg, btn_raw = (payload.split("||", 1) + [""])[:2] if "||" in payload else (payload, "")
    msg = msg.strip()
    reply_markup = _parse_broadcast_buttons(btn_raw)

    await message.reply_text(f"📣 Broadcasting to {len(all_users)} users...")

    async def send_one(uid: int):
        return await client.send_message(chat_id=uid, text=msg, reply_markup=reply_markup, parse_mode=enums.ParseMode.HTML)

    sent, failed = await _broadcast_to_all_users(client, send_one)
    await message.reply_text(f"✅ Done! Sent: {sent}, Failed: {failed}")

# ================== CLEAN DATA COMMANDS ==================
@app.on_message(filters.command("cleanall") & filters.private)
async def cleanall_cmd(client, message):
    if not is_owner(message.from_user.id):
        await message.reply_text("❌ Owner only command.")
        return

    await message.reply_text(
        "⚠️ WARNING: This will delete ALL data including:\n"
        f"• {len(videos)} videos\n"
        f"• {len(groups)} groups\n"
        f"• {len(all_users)} users\n"
        f"• {len(clone_tokens)} clones\n"
        f"• All admins, settings\n\n"
        "Type /confirmclean to proceed.\n"
        "This action CANNOT be undone!\n\n"
        f"Base owners will be preserved: {sorted(list(BASE_OWNER_IDS))}"
    )

@app.on_message(filters.command("confirmclean") & filters.private)
async def confirmclean_cmd(client, message):
    if not is_owner(message.from_user.id):
        await message.reply_text("❌ Owner only command.")
        return

    global videos, groups, admins_list, all_users, verified_users_groups
    global video_history_users, clone_tokens, settings_data, welcome_messages_data, user_steps_data, share_status_data
    global extra_owner_ids

    user_id = message.from_user.id

    videos = []
    groups = {}
    admins_list = []
    all_users = set()
    verified_users_groups = {}
    video_history_users = {}
    clone_tokens = []
    settings_data = {}
    welcome_messages_data = {"welcome_messages": []}
    user_steps_data = {"users": {}}
    share_status_data = {"users": {}}
    extra_owner_ids = set()

    save_json(VIDEOS_FILE, [])
    save_json(GROUPS_FILE, {})
    save_json(ADMINS_FILE, {"admins": []})
    save_json(USERS_FILE, {"users": []})
    save_json(VERIFIED_GROUP_FILE, {"users": {}})
    save_json(VIDEO_HISTORY_FILE, {"users": {}})
    save_json(CLONES_FILE, {"tokens": []})
    save_json(OWNERS_FILE, {"owners": []})
    save_json(SETTINGS_FILE, {})
    save_json(WELCOME_MESSAGES_FILE, {"welcome_messages": []})
    save_json(USER_STEPS_FILE, {"users": {}})
    save_json(SHARE_STATUS_FILE, {"users": {}})

    await message.reply_text(
        "✅ ALL DATA CLEANED SUCCESSFULLY!\n\n"
        f"📊 Statistics after cleanup:\n"
        f"• Videos: 0\n"
        f"• Groups: 0\n"
        f"• Users: 0\n"
        f"• Clones: 0\n"
        f"• Admins: 0\n\n"
        f"👑 Base owners preserved: {sorted(list(BASE_OWNER_IDS))}\n"
        f"🔧 All settings reset to defaults\n\n"
        "🔄 You can now start adding new data!"
    )

    await do_backup(client, reason="clean-all-data")
    logger.info(f"All data cleaned by owner {user_id}")

# ================== ADMIN MANAGEMENT COMMANDS ==================
@app.on_message(filters.command("addadmin") & filters.private)
async def addadmin_cmd(client, message):
    if not is_owner(message.from_user.id):
        return
    args = message.text.split()
    if len(args) < 2:
        await message.reply_text("Usage: /addadmin <id>")
        return
    try:
        new_id = int(args[1])
    except ValueError:
        await message.reply_text("❌ Invalid ID.")
        return

    if new_id in owners_set():
        await message.reply_text("✅ Owner is already admin.")
        return

    if new_id not in admins_list:
        admins_list.append(new_id)
        save_admins()
    await message.reply_text(f"✅ Added admin: {new_id}")

@app.on_message(filters.command("removeadmin") & filters.private)
async def removeadmin_cmd(client, message):
    if not is_owner(message.from_user.id):
        return
    args = message.text.split()
    if len(args) < 2:
        await message.reply_text("Usage: /removeadmin <id>")
        return
    try:
        rem_id = int(args[1])
    except ValueError:
        await message.reply_text("❌ Invalid ID.")
        return

    if rem_id in admins_list:
        admins_list.remove(rem_id)
        save_admins()
        await message.reply_text(f"✅ Removed admin: {rem_id}")
    else:
        await message.reply_text("❌ Admin not found.")

@app.on_message(filters.command("listadmins") & filters.private)
async def listadmins_cmd(client, message):
    if not is_owner(message.from_user.id):
        return
    lst = sorted(set(admins_list))
    if not lst:
        await message.reply_text("No extra admins.")
        return
    await message.reply_text("👤 Admins:\n" + "\n".join(str(x) for x in lst))

@app.on_message(filters.command("addowner") & filters.private)
async def addowner_cmd(client, message):
    if not is_owner(message.from_user.id):
        return
    args = message.text.split()
    if len(args) < 2:
        await message.reply_text("Usage: /addowner <id>")
        return
    try:
        oid = int(args[1])
    except ValueError:
        await message.reply_text("❌ Invalid ID.")
        return

    if oid in BASE_OWNER_IDS or oid in extra_owner_ids:
        await message.reply_text("✅ Already an owner.")
        return

    extra_owner_ids.add(oid)
    save_owners()
    await message.reply_text(f"✅ Added owner: {oid}")

@app.on_message(filters.command("removeowner") & filters.private)
async def removeowner_cmd(client, message):
    if not is_owner(message.from_user.id):
        return
    args = message.text.split()
    if len(args) < 2:
        await message.reply_text("Usage: /removeowner <id>")
        return
    try:
        oid = int(args[1])
    except ValueError:
        await message.reply_text("❌ Invalid ID.")
        return

    if oid in BASE_OWNER_IDS:
        await message.reply_text("❌ Cannot remove a base owner.")
        return

    if oid in extra_owner_ids:
        extra_owner_ids.remove(oid)
        save_owners()
        await message.reply_text(f"✅ Removed owner: {oid}")
    else:
        await message.reply_text("❌ Owner not found.")

@app.on_message(filters.command("listowners") & filters.private)
async def listowners_cmd(client, message):
    if not is_owner(message.from_user.id):
        return
    owners = sorted(list(owners_set()))
    await message.reply_text("👑 Owners:\n" + "\n".join(str(x) for x in owners))

# ================== VIDEO HANDLER ==================
@app.on_message(filters.video & filters.private)
async def video_handler(client, message):
    if not is_admin(message):
        return
    if message.video:
        add_video(message.video.file_id)
        await message.reply_text(f"✅ Video saved. Total: {len(videos)}")

# ================== BACKUP COMMANDS ==================
@app.on_message(filters.command("backup") & filters.private)
async def backup_cmd(client, message):
    if not is_admin(message):
        return
    ok, msg = await do_backup(client, reason=f"manual-by-{message.from_user.id}")
    await message.reply_text(msg)

@app.on_message(filters.command("restore") & filters.private)
async def restore_cmd(client, message):
    if not is_owner(message.from_user.id):
        return

    if not (message.reply_to_message and message.reply_to_message.document):
        await message.reply_text("Reply to a backup .json file with /restore")
        return

    try:
        doc = message.reply_to_message.document
        file_content = await client.download_media(doc, in_memory=True)
        payload = json.loads(file_content.read().decode("utf-8"))
        apply_backup_payload(payload)
    except Exception as e:
        await message.reply_text(f"❌ Restore failed: {e}")
        return

    await message.reply_text(f"✅ Restored from backup.\nUsers: {len(all_users)}\nVideos: {len(videos)}")

# ================== CLONE BOT MANAGEMENT ==================
running_clone_apps: Dict[str, object] = {}

async def start_clone_app(token: str) -> Tuple[bool, str]:
    token = (token or "").strip()
    if not token:
        return False, "Empty token."
    if token == BOT_TOKEN:
        return False, "This is the main bot token."
    if token in running_clone_apps:
        return True, "Already running."

    try:
        clone_app = Sri(
            f"clone_{token[-10:]}",
            api_id=API_ID,
            api_hash=API_HASH,
            bot_token=token,
            signature="Sri",
            in_memory=True,
            workdir=SESSION_DIR,
            proxy=PROXY
        )
        
        @clone_app.on_message(filters.command("start") & filters.private)
        async def clone_start(client, m):
            await m.reply_text("🤖 Clone Bot is running!\n\nUse /help for commands.")
        
        await clone_app.start()
        running_clone_apps[token] = clone_app
        return True, "Started."
    except Exception as e:
        logger.exception("Failed to start clone")
        return False, str(e)

async def stop_clone_app(token: str) -> Tuple[bool, str]:
    token = (token or "").strip()
    app = running_clone_apps.get(token)
    if not app:
        return True, "Not running."

    try:
        await app.stop()
    except Exception as e:
        logger.exception("Failed to stop clone")
        return False, str(e)
    finally:
        running_clone_apps.pop(token, None)

    return True, "Stopped."

@app.on_message(filters.command("addclone") & filters.private)
async def addclone_cmd(client, message):
    if not is_owner(message.from_user.id):
        return
    args = message.text.split()
    if len(args) < 2:
        await message.reply_text("Usage: /addclone <bot_token>")
        return
    token = args[1].strip()
    if not token:
        await message.reply_text("❌ Empty token.")
        return
    if token in clone_tokens:
        await message.reply_text("✅ Already added.")
        return

    clone_tokens.append(token)
    save_clones()

    ok, msg = await start_clone_app(token)
    await message.reply_text(("✅ Clone added & started." if ok else "❌ Clone add failed.") + f"\n{msg}")

@app.on_message(filters.command("listclones") & filters.private)
async def listclones_cmd(client, message):
    if not is_owner(message.from_user.id):
        return
    if not clone_tokens:
        await message.reply_text("No clones added.")
        return

    lines = ["🤖 CLONE BOTS:\n"]
    for i, tok in enumerate(clone_tokens, start=1):
        status = "✅ running" if tok in running_clone_apps else "⏸ not running"
        tail = tok[-10:] if len(tok) > 10 else tok
        lines.append(f"{i}. ...{tail} — {status}")
    lines.append("\nUse: /removeclone <number>")
    await message.reply_text("\n".join(lines))

@app.on_message(filters.command("removeclone") & filters.private)
async def removeclone_cmd(client, message):
    if not is_owner(message.from_user.id):
        return
    args = message.text.split()
    if len(args) < 2:
        await message.reply_text("Usage: /removeclone <number>")
        return
    try:
        idx = int(args[1]) - 1
    except ValueError:
        await message.reply_text("❌ Invalid number.")
        return

    if idx < 0 or idx >= len(clone_tokens):
        await message.reply_text("❌ Clone number not found.")
        return

    tok = clone_tokens.pop(idx)
    save_clones()

    ok, msg = await stop_clone_app(tok)
    await message.reply_text(("✅ Clone removed." if ok else "❌ Failed to stop clone.") + f"\n{msg}")

# ================== ERROR HANDLER ==================
@app.on_error()
async def on_error(client, update, error):
    logger.exception("Unhandled error: %s", error)

# ================== MAIN ==================
if __name__ == "__main__":
    print("=" * 50)
    print("Bot starting with srigram integration...")
    print(f"Bot Token: {BOT_TOKEN[:10]}...")
    print(f"API ID: {API_ID}")
    print(f"Proxy: {PROXY['scheme']}://{PROXY['hostname']}:{PROXY['port']}")
    print("=" * 50)
    
    session_file = os.path.join(SESSION_DIR, f"{app.name}.session")

    try:
        app.run()
    except sqlite3.OperationalError as e:
        if "database is locked" in str(e).lower() and os.path.exists(session_file):
            logger.warning("Session database locked. Removing stale session file and retrying.")
            os.remove(session_file)
            app.run()
        else:
            raise