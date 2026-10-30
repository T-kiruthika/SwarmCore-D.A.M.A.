import os
import time
import requests
import datetime
import threading
import re
import json
import sqlite3
import glob
from dotenv import load_dotenv

from core.blackboard_orchestrator import MiddlewareEventLoop
from core.brain import ResilientBrain

load_dotenv()

class TelegramBlackboardService:
    def __init__(self, role="student"):
        self.role = role

        if self.role == "admin":
            self.token = os.getenv("ADMIN_BOT_TOKEN")
        else:

            self.token = os.getenv("STUDENT_BOT_TOKEN", os.getenv("TELEGRAM_BOT_TOKEN"))

        self.url = f"https://api.telegram.org/bot{self.token.strip()}/" if self.token and "YOUR_" not in self.token else None
        self.offset = None
        self.startup_time = int(time.time()) - 60
        self.proof_dir = os.path.abspath("proof_uploads")
        os.makedirs(self.proof_dir, exist_ok=True)
        self.brain = ResilientBrain()

    def _get_updates(self):
        if not self.url:
            return []
        try:
            res = requests.get(self.url + "getUpdates", params={"timeout": 15, "offset": self.offset}, timeout=25)
            data = res.json()
            return data.get("result", [])
        except requests.exceptions.ReadTimeout:
            return []
        except Exception:
            return []

    def _send_message(self, chat_id, text, needs_buttons=False, target_id=None):
        if not self.url or not text:
            return

        payload = {"chat_id": chat_id, "text": str(text), "parse_mode": "HTML"}
        is_rejection = "DECLINED" in str(text).upper() or "APPROVED (MANAGER OVERRIDE)" in str(text).upper()

        if not is_rejection and self.role == "admin":
            if needs_buttons or "MANAGER OVERRIDE REQUIRED" in str(text).upper() or "hitl" in str(text).lower():
                if not target_id or target_id == "UNKNOWN":
                    id_match = re.findall(r'\b[A-Za-z0-9_-]{7,20}\b', str(text))
                    target_id = "UNKNOWN"
                    for match in id_match:
                        if any(c.isalpha() for c in match) and any(c.isdigit() for c in match):
                            target_id = match
                            break

                if target_id != "UNKNOWN":
                    payload["reply_markup"] = {
                        "inline_keyboard": [[
                            {"text": " Approve Request", "callback_data": f"hitl_approve_{target_id}"},
                            {"text": " Decline Request", "callback_data": f"hitl_decline_{target_id}"}
                        ]]
                    }

        try:
            resp = requests.post(self.url + "sendMessage", json=payload, timeout=20)
            if resp.status_code != 200:
                plain_text = re.sub(r'<[^>]+>', '', str(text)).replace("**", "")
                fallback_payload = {"chat_id": chat_id, "text": plain_text}
                if "reply_markup" in payload:
                    fallback_payload["reply_markup"] = payload["reply_markup"]
                requests.post(self.url + "sendMessage", json=fallback_payload, timeout=20)
        except Exception as e:
            print(f" Telegram Send Error ({self.role}): {e}")

    def _answer_callback(self, callback_id, text):
        if not self.url:
            return
        try:
            requests.post(self.url + "answerCallbackQuery", json={"callback_query_id": callback_id, "text": text}, timeout=15)
        except:
            pass

    def _clear_inline_buttons(self, chat_id, message_id):
        if not self.url:
            return
        try:
            requests.post(
                self.url + "editMessageReplyMarkup",
                json={"chat_id": chat_id, "message_id": message_id, "reply_markup": {"inline_keyboard": []}},
                timeout=10
            )
        except:
            pass

    def _download_file(self, file_id, user_id):
        if not self.url:
            return None
        try:
            res = requests.get(self.url + "getFile", params={"file_id": file_id}, timeout=15).json()
            if not res.get("ok"):
                return None
            file_path = res["result"]["file_path"]
            ext = file_path.split(".")[-1]
            file_url = f"https://api.telegram.org/file/bot{self.token.strip()}/{file_path}"
            file_data = requests.get(file_url, timeout=20).content
            timestamp = datetime.datetime.now().strftime("%Y%m%d")
            filename = f"{timestamp}_{user_id}_proof.{ext}"
            full_path = os.path.join(self.proof_dir, filename)
            with open(full_path, "wb") as f:
                f.write(file_data)
            return full_path
        except Exception as e:
            print(f"[Telegram Download Error]: {e}")
            return None

    def _infer_domain_from_id(self, entity_id):
        """Dynamically discovers active domain prefixes from files in WATCH_DIRECTORY (Zero Hardcoding)."""
        eid_up = str(entity_id).upper()
        watch_dir = os.getenv("WATCH_DIRECTORY", "data")
        if os.path.exists(watch_dir):
            active_prefixes = {f.split("_")[0].upper() for f in os.listdir(watch_dir) if "_" in f and not f.startswith("~$")}
            for prefix in active_prefixes:
                if prefix in eid_up:
                    return prefix
        return "ALL"

    def _process_mission_thread(self, chat_id, wrapped_text, target_file):
        print(f" [{self.role.upper()} BOT] Starting Blackboard Mission for Chat: {chat_id}")
        try:
            orchestrator = MiddlewareEventLoop()
            orchestrator.run_mission(wrapped_text, target_file)
            print(f" [{self.role.upper()} BOT] Mission completed successfully.")
        except Exception as e:
            print(f"[Telegram Thread Error]: {e}")
            self._send_message(chat_id, " <b>System Error:</b> Could not complete the request.")

    def handle_incoming(self, chat_id, user_text, file_id=None):
        print(f" [{self.role.upper()} BOT] Message received from {chat_id}: {user_text}")
        is_manager_override = "MANAGER OVERRIDE DECISION" in user_text

        casual_greetings = ['hi', 'hello', 'hey', '/start', 'start']
        if user_text.lower().strip() in casual_greetings:
            msg = " Hello! I am the Executive Admin Terminal." if self.role == "admin" else " Hello! I am the Student Support & Inquiry Node."
            self._send_message(chat_id, f"{msg} Provide your Official ID (e.g., 2026EDU0136) and your question or leave request!")
            return

        target_id = "UNKNOWN"
        id_match = re.findall(r'\b[A-Za-z0-9_-]{6,20}\b', user_text)
        for match in id_match:
            if any(c.isalpha() for c in match) and any(c.isdigit() for c in match):
                target_id = match.upper()
                break

        if file_id:
            if target_id == "UNKNOWN":
                self._send_message(chat_id, " Please include your Official ID (e.g., 2026EDU0136) in the caption so I can authenticate your upload.")
                return

            self._send_message(chat_id, f" <i>Downloading document for {target_id}...</i>")
            file_path = self._download_file(file_id, target_id)

            if file_path:
                user_text += f" | LATE UPLOAD RECEIVED: DOCUMENT ATTACHED: YES"
                self._send_message(chat_id, " <i>Document secured. Resuming audit...</i>")
            else:
                self._send_message(chat_id, " <i>Failed to download document. Please try again.</i>")
                return

        is_action_command = any(w in user_text.lower() for w in ["override", "hitl_", "recalculate", "system boot"])
        if not file_id and not is_manager_override and not is_action_command and self.role == "student":
            if target_id == "UNKNOWN":
                self._send_message(chat_id, " Please include your Official ID (e.g., 2026EDU0136) in your message so I can locate your records.")
                return

            inferred_domain = self._infer_domain_from_id(target_id)
            self._send_message(chat_id, f" <i>Checking records for {target_id}...</i>")
            try:
                payload = {
                    "user_id": target_id,
                    "domain": inferred_domain,
                    "message": user_text
                }
                res = requests.post("http://127.0.0.1:8000/api/v1/chat", json=payload, timeout=30)
                if res.status_code == 200:
                    reply_msg = res.json().get("message", "I couldn't process that.")
                    self._send_message(chat_id, reply_msg)
                else:
                    self._send_message(chat_id, " <b>System Error:</b> Chat Node unavailable.")
            except Exception as e:
                self._send_message(chat_id, f" <b>System Error:</b> Connection refused ({e}).")
            return

        if self.role == "admin":
            if not is_manager_override:
                wrapped_text = f"[SYSTEM WRAPPER]\n[CHAT_ID: {chat_id}]\n\nUSER MESSAGE: \"{user_text}\"\nCRITICAL RULES: Admin terminal."
            else:
                wrapped_text = f"[CHAT_ID: {chat_id}]\n\n{user_text}"
        else:
            wrapped_text = f"[SYSTEM WRAPPER]\n[CHAT_ID: {chat_id}]\n\nUSER MESSAGE: \"{user_text}\""

        watch_dir = os.getenv("WATCH_DIRECTORY", "data")
        available_files = [f for f in os.listdir(watch_dir) if f.endswith(('.xlsx', '.db')) and not f.startswith('~$')]

        if not available_files:
            self._send_message(chat_id, " <b>System Error:</b> No legacy data nodes connected.")
            return

        if is_manager_override:
            req_dbs = [f for f in available_files if 'request' in f.lower() and f.endswith('.db')]
            target_filename = req_dbs[0] if req_dbs else available_files[0]
        else:
            prompt = f"ACT AS: AI Concierge. USER REQUEST: \"{wrapped_text}\" AVAILABLE FILES: {available_files}. MISSION: Identify target file and domain. Output ONLY valid JSON: {{\"target_file\": \"filename\", \"domain\": \"Domain\"}}"
            route_data = {}
            response, _ = self.brain.think(prompt, agent_role="concierge")
            if response:
                try:
                    route_data = json.loads(response.replace("```json", "").replace("```", "").strip())
                except:
                    pass
            target_filename = route_data.get("target_file", available_files[0])

        target_file = os.path.join(watch_dir, target_filename)
        mission_thread = threading.Thread(target=self._process_mission_thread, args=(chat_id, wrapped_text, target_file), daemon=True)
        mission_thread.start()

    def run_polling(self):
        if not self.url:
            return
        print(f" [{self.role.upper()} BOT] Online and awaiting requests...")
        try:
            initial_updates = requests.get(self.url + "getUpdates", params={"timeout": 5}, timeout=10).json().get("result", [])
            if initial_updates:
                self.offset = initial_updates[-1]['update_id'] + 1
        except:
            pass

        while True:
            updates = self._get_updates()
            for update in updates:
                self.offset = update['update_id'] + 1
                if 'callback_query' in update:
                    cb = update['callback_query']
                    data = cb['data']
                    chat_id = cb['message']['chat']['id']
                    msg_id = cb['message']['message_id']

                    if data.startswith("hitl_approve_"):
                        self._answer_callback(cb['id'], "Approved!")
                        self._clear_inline_buttons(chat_id, msg_id)
                        decision_text = f"MANAGER OVERRIDE DECISION: {data}"
                        self.handle_incoming(chat_id, decision_text)
                    elif data.startswith("hitl_decline_"):
                        self._answer_callback(cb['id'], "Declined.")
                        self._clear_inline_buttons(chat_id, msg_id)
                        decision_text = f"MANAGER OVERRIDE DECISION: {data}"
                        self.handle_incoming(chat_id, decision_text)

                elif 'message' in update:
                    msg = update['message']
                    if msg.get('date', 0) < self.startup_time:
                        continue

                    user_text = msg.get('text', msg.get('caption', ''))
                    file_id = None
                    if 'document' in msg:
                        file_id = msg['document']['file_id']
                    elif 'photo' in msg:
                        file_id = msg['photo'][-1]['file_id']

                    if user_text.strip() or file_id:
                        self.handle_incoming(msg['chat']['id'], user_text, file_id)
            time.sleep(2)

def start_student_bot():
    TelegramBlackboardService(role="student").run_polling()

def start_admin_bot():
    TelegramBlackboardService(role="admin").run_polling()

if __name__ == "__main__":
    admin_tok = (os.getenv("ADMIN_BOT_TOKEN") or "").strip()
    student_tok = (os.getenv("STUDENT_BOT_TOKEN") or os.getenv("TELEGRAM_BOT_TOKEN") or "").strip()

    if student_tok and student_tok != admin_tok and "YOUR_" not in student_tok:
        t1 = threading.Thread(target=start_student_bot, daemon=True)
        t1.start()
        print("[Telegram] Student Bot thread started on distinct token.")
    else:
        print("ℹ [Telegram] Student & Admin share the token. Student inquiries routed via Web Portal API Gateway.")

    t2 = threading.Thread(target=start_admin_bot, daemon=False)
    t2.start()
