#!/usr/bin/env python3
"""
Zero-Dependency Clinic Appointment & Lead Capture Bot (Telegram Bot API)
Runs on any Linux VPS with Python 3.8+ (no external pip packages required).
"""

import json
import os
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request

BOT_TOKEN = os.environ.get("BOT_TOKEN", "YOUR_TELEGRAM_BOT_TOKEN")
OWNER_CHAT_ID = os.environ.get("OWNER_CHAT_ID", "YOUR_TELEGRAM_CHAT_ID")
CLINIC_NAME = os.environ.get("CLINIC_NAME", "Smile & Skin Care Clinic, Kolkata")
CLINIC_ADDRESS = os.environ.get("CLINIC_ADDRESS", "Salt Lake Sector 3, Kolkata 700106")
CLINIC_HOURS = os.environ.get("CLINIC_HOURS", "Mon to Sat: 10:00 AM to 8:00 PM | Sun: 10:00 AM to 2:00 PM")
CLINIC_PHONE = os.environ.get("CLINIC_PHONE", "+919078624327")
DB_PATH = os.environ.get("DB_PATH", "clinic_leads.db")

API_BASE = f"https://api.telegram.org/bot{BOT_TOKEN}"

SERVICES = [
    ("Dental Checkup & Scaling", "Rs 500"),
    ("Root Canal / Crown", "Consultation"),
    ("Skin & Acne Consultation", "Rs 700"),
    ("Hair / Laser Treatment", "Consultation"),
]

SLOTS = [
    "Morning (10 AM - 1 PM)",
    "Afternoon (2 PM - 5 PM)",
    "Evening (5 PM - 8 PM)",
]

USER_STATE = {}


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id TEXT,
            patient_name TEXT,
            phone TEXT,
            service TEXT,
            preferred_day TEXT,
            slot TEXT,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()
    conn.close()


def save_appointment(chat_id, name, phone, service, day, slot):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO appointments (chat_id, patient_name, phone, service, preferred_day, slot)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (str(chat_id), name, phone, service, day, slot),
    )
    appt_id = cur.lastrowid
    conn.commit()
    conn.close()
    return appt_id


def get_recent_leads(limit=10):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT id, patient_name, phone, service, preferred_day, slot, status FROM appointments ORDER BY id DESC LIMIT ?",
        (limit,),
    )
    rows = cur.fetchall()
    conn.close()
    return rows


def tg_request(method, payload=None):
    url = f"{API_BASE}/{method}"
    data = json.dumps(payload or {}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=35) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        print(f"HTTP Error {e.code}: {e.read().decode('utf-8', errors='ignore')}")
    except Exception as e:
        print(f"Request error ({method}): {e}")
    return None


def send_message(chat_id, text, reply_markup=None):
    payload = {"chat_id": chat_id, "text": text}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    return tg_request("sendMessage", payload)


def answer_callback(callback_id):
    tg_request("answerCallbackQuery", {"callback_query_id": callback_id})


def main_menu_keyboard():
    return {
        "inline_keyboard": [
            [{"text": "Book Appointment", "callback_data": "menu_book"}],
            [
                {"text": "Services & Fees", "callback_data": "menu_services"},
                {"text": "Timings & Location", "callback_data": "menu_location"},
            ],
            [{"text": "Talk to Reception", "callback_data": "menu_contact"}],
        ]
    }


def services_keyboard():
    rows = []
    for idx, (name, price) in enumerate(SERVICES):
        rows.append([{"text": f"{name} ({price})", "callback_data": f"svc_{idx}"}])
    rows.append([{"text": "Back to Menu", "callback_data": "menu_home"}])
    return {"inline_keyboard": rows}


def day_keyboard():
    return {
        "inline_keyboard": [
            [
                {"text": "Today", "callback_data": "day_Today"},
                {"text": "Tomorrow", "callback_data": "day_Tomorrow"},
            ],
            [{"text": "This Weekend", "callback_data": "day_Weekend"}],
            [{"text": "Cancel", "callback_data": "menu_home"}],
        ]
    }


def slot_keyboard():
    rows = [[{"text": s, "callback_data": f"slot_{idx}"}] for idx, s in enumerate(SLOTS)]
    rows.append([{"text": "Cancel", "callback_data": "menu_home"}])
    return {"inline_keyboard": rows}


def handle_start(chat_id, first_name):
    USER_STATE.pop(chat_id, None)
    text = (
        f"Welcome to {CLINIC_NAME}, {first_name}!\n\n"
        "I can help you book an appointment in 30 seconds, check consultation fees, or share clinic timings.\n\n"
        "Please choose an option below:"
    )
    send_message(chat_id, text, main_menu_keyboard())


def handle_callback(cb):
    cb_id = cb["id"]
    chat_id = cb["message"]["chat"]["id"]
    data = cb.get("data", "")
    answer_callback(cb_id)

    if data == "menu_home":
        USER_STATE.pop(chat_id, None)
        send_message(chat_id, f"{CLINIC_NAME}\nHow can we help you today?", main_menu_keyboard())

    elif data == "menu_services":
        lines = [f"{CLINIC_NAME} Services:\n"]
        for name, price in SERVICES:
            lines.append(f"• {name}: {price}")
        lines.append("\nTap Book Appointment to reserve your slot.")
        send_message(chat_id, "\n".join(lines), main_menu_keyboard())

    elif data == "menu_location":
        text = (
            f"{CLINIC_NAME}\n"
            f"Address: {CLINIC_ADDRESS}\n"
            f"Hours: {CLINIC_HOURS}\n"
            f"Phone: {CLINIC_PHONE}"
        )
        send_message(chat_id, text, main_menu_keyboard())

    elif data == "menu_contact":
        send_message(
            chat_id,
            f"You can call our reception directly at {CLINIC_PHONE} during clinic hours ({CLINIC_HOURS}), or book a callback slot here.",
            main_menu_keyboard(),
        )

    elif data == "menu_book":
        USER_STATE[chat_id] = {"step": "service"}
        send_message(chat_id, "Step 1 of 4: Which service are you looking for?", services_keyboard())

    elif data.startswith("svc_"):
        idx = int(data.split("_")[1])
        svc_name = SERVICES[idx][0]
        USER_STATE[chat_id] = {"step": "day", "service": svc_name}
        send_message(chat_id, f"Selected: {svc_name}\n\nStep 2 of 4: Which day works best?", day_keyboard())

    elif data.startswith("day_"):
        day = data.split("_", 1)[1]
        state = USER_STATE.get(chat_id, {})
        state["day"] = day
        state["step"] = "slot"
        USER_STATE[chat_id] = state
        send_message(chat_id, f"Day: {day}\n\nStep 3 of 4: Choose your preferred time slot:", slot_keyboard())

    elif data.startswith("slot_"):
        idx = int(data.split("_")[1])
        slot = SLOTS[idx]
        state = USER_STATE.get(chat_id, {})
        state["slot"] = slot
        state["step"] = "name"
        USER_STATE[chat_id] = state
        send_message(chat_id, f"Slot: {slot}\n\nStep 4 of 4: Please type the patient's full name:")


def handle_text(chat_id, text, first_name):
    if text.startswith("/start"):
        handle_start(chat_id, first_name)
        return

    if text.startswith("/leads") and str(chat_id) == str(OWNER_CHAT_ID):
        rows = get_recent_leads(10)
        if not rows:
            send_message(chat_id, "No appointments recorded yet.")
            return
        lines = ["Latest 10 Appointments:\n"]
        for r in rows:
            lines.append(f"#{r[0]} | {r[1]} ({r[2]})\n{r[3]} | {r[4]} {r[5]} | {r[6]}\n")
        send_message(chat_id, "\n".join(lines))
        return

    state = USER_STATE.get(chat_id)
    if not state:
        handle_start(chat_id, first_name)
        return

    step = state.get("step")
    if step == "name":
        state["name"] = text.strip()
        state["step"] = "phone"
        USER_STATE[chat_id] = state
        send_message(chat_id, "Almost done! Please enter your 10-digit WhatsApp / mobile number:")

    elif step == "phone":
        phone = text.strip()
        name = state.get("name", first_name)
        service = state.get("service", "Consultation")
        day = state.get("day", "Today")
        slot = state.get("slot", "Morning")

        appt_id = save_appointment(chat_id, name, phone, service, day, slot)
        USER_STATE.pop(chat_id, None)

        confirm_msg = (
            f"Appointment Request Received (#{appt_id})\n\n"
            f"Patient: {name}\n"
            f"Phone: {phone}\n"
            f"Service: {service}\n"
            f"When: {day}, {slot}\n\n"
            f"Our team at {CLINIC_NAME} will confirm your exact token time shortly."
        )
        send_message(chat_id, confirm_msg, main_menu_keyboard())

        if OWNER_CHAT_ID and OWNER_CHAT_ID != "YOUR_TELEGRAM_CHAT_ID":
            owner_msg = (
                f"NEW CLINIC LEAD #{appt_id}\n"
                f"Name: {name}\n"
                f"Phone: {phone}\n"
                f"Service: {service}\n"
                f"Requested: {day} ({slot})"
            )
            send_message(OWNER_CHAT_ID, owner_msg)


def main():
    if BOT_TOKEN == "YOUR_TELEGRAM_BOT_TOKEN":
        print("Set BOT_TOKEN environment variable before running.")
        return
    init_db()
    print(f"Bot started for {CLINIC_NAME}...")
    offset = None
    while True:
        params = {"timeout": 25}
        if offset is not None:
            params["offset"] = offset
        res = tg_request("getUpdates", params)
        if not res or not res.get("ok"):
            time.sleep(3)
            continue
        for update in res.get("result", []):
            offset = update["update_id"] + 1
            if "callback_query" in update:
                handle_callback(update["callback_query"])
            elif "message" in update and "text" in update["message"]:
                msg = update["message"]
                chat_id = msg["chat"]["id"]
                first_name = msg.get("from", {}).get("first_name", "there")
                handle_text(chat_id, msg["text"], first_name)


if __name__ == "__main__":
    main()