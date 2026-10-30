import os
import time
import json
import requests
import hashlib
import glob
import re
import logging
import sqlite3
import pandas as pd
from dotenv import load_dotenv

from core.brain import ResilientBrain
from core.bridge import LegacyBridge
from core.logger import BlackboardLogger
from core.reader import PolicyReader
from agents.discovery import DiscoveryAgent
from agents.actor import SandboxActuator
from agents.fixer import FixerAgent
from agents.transactional import TransactionalAgent

load_dotenv()

class SharedBlackboard:
    """The Central State Object"""
    def __init__(self):
        self.state = {
            "current_event": "idle",
            "event_type": "USER_REQUEST",
            "user_goal": None,
            "target_file": None,
            "domain": "General",
            "required_columns": ["ALL"],
            "focused_columns": ["ALL"],
            "schema_context": None,
            "json_patch": None,
            "execution_logs": [],
            "error_trace": None,
            "retry_count": 0,
            "max_retries": 3,
            "compliance_report": None,
            "shrunk_policy": None,
            "status": "waiting",
            "extracted_transaction": None,
            "flow3_eval_result": None,
            "mission_latency_sec": 0.0
        }

    def update(self, key, value):
        self.state[key] = value

    def reset(self):
        self.__init__()

class UnifiedAgentCore:
    """The Multi-Agent Suite (Fully Wired to APIs)"""
    def __init__(self, blackboard):
        self.bb = blackboard

        self.brain = ResilientBrain()
        self.bridge = LegacyBridge()
        self.logger = BlackboardLogger()
        self.reader = PolicyReader()

        self.discovery = DiscoveryAgent(self.brain)
        self.transactional = TransactionalAgent(self.brain)
        self.actuator = SandboxActuator()
        self.fixer = FixerAgent(self.brain)

    def _get_dynamic_policy(self, target_file):
        """THE DYNAMIC POLICY LOADER"""
        base_name = os.path.basename(target_file)
        domain_prefix = base_name.split("_")[0] if "_" in base_name else "System"

        event_type = self.bb.state.get("event_type", "")
        target_flow = "Flow3" if event_type in ["USER_REQUEST", "HITL_RESOLUTION"] else "Flow1"

        policy_text = ""
        policies_dir = os.path.abspath("policies")
        if os.path.exists(policies_dir):
            for file in os.listdir(policies_dir):
                if file.startswith(domain_prefix) and target_flow in file and file.endswith(".pdf"):
                    policy_text += f"--- POLICY DOCUMENT: {file} ---\n"
                    policy_text += self.reader.get_prompt_ready_text(os.path.join(policies_dir, file)) + "\n\n"

        return policy_text if policy_text else "No specific policy found. Infer rules from schema."

    def _get_dynamic_chat_id(self):
        """Dynamically routes Telegram messages to the correct user or falls back to Admin."""
        user_req = str(self.bb.state.get('user_goal', ''))
        match = re.search(r'\[CHAT_ID:\s*(\d+)\]', user_req)
        if match:
            return match.group(1)
        return os.getenv("ADMIN_CHAT_ID")

    def _get_expected_context(self):
        """Builds the deterministic context lock dictionary for the Actuator Shield."""
        ext_tx = self.bb.state.get("extracted_transaction") or {}
        expected_id = ext_tx.get("target_entity_id")
        return {
            "expected_entity_id": expected_id,
            "event_type": self.bb.state.get("event_type", "SYSTEM_BOOT"),
            "domain": self.bb.state.get("domain", "General")
        }

    def _dispatch_enterprise_alert(self, alert_dict):
        """Routes messages to Admin Bot (with buttons) or Student Bot (no buttons) based on role & content."""
        admin_token = os.getenv("ADMIN_BOT_TOKEN")
        student_token = os.getenv("STUDENT_BOT_TOKEN", os.getenv("TELEGRAM_BOT_TOKEN"))
        default_chat_id = os.getenv("ADMIN_CHAT_ID")

        message_text = alert_dict.get("message", "")
        if not message_text or not str(message_text).strip():
            return

        msg_clean = str(message_text).replace('\\n', '\n').replace('<br>', '\n').replace('</br>', '')
        msg_clean = re.sub(r'<(?!/?(b|strong|i|em|u|ins|s|strike|del|a|code|pre)\b)[^>]+>', '', msg_clean)

        is_hitl_resolution = (self.bb.state.get("event_type") == "HITL_RESOLUTION")
        needs_buttons = alert_dict.get("requires_hitl_buttons", False)
        target_id = alert_dict.get("target_entity_id", "UNKNOWN")
        alert_type = alert_dict.get("notification_category", "")

        is_student_doc_prompt = any(
            kw in msg_clean.lower()
            for kw in ["paperclip", "supporting documentation", "upload a clear photo", "document required", "attach supporting"]
        ) or alert_type in ["missing_document", "missing_info"]

        if is_hitl_resolution or is_student_doc_prompt:
            needs_buttons = False
        elif "MANAGER OVERRIDE REQUIRED" in msg_clean.upper() or alert_type == "HITL_Override":
            needs_buttons = True

        if needs_buttons:
            if not admin_token or not default_chat_id or "YOUR_" in admin_token:
                return
            url = f"https://api.telegram.org/bot{admin_token.strip()}/sendMessage"
            payload = {
                "chat_id": default_chat_id.strip(),
                "text": msg_clean,
                "parse_mode": "HTML",
                "reply_markup": {
                    "inline_keyboard": [
                        [
                            {"text": " Approve", "callback_data": f"hitl_approve_{target_id}"},
                            {"text": " Decline", "callback_data": f"hitl_decline_{target_id}"}
                        ]
                    ]
                }
            }
            try:
                requests.post(url, json=payload, timeout=10)
                print(f"[Router] HITL Override sent to Admin Bot for {target_id}.")
            except Exception as e:
                print(f"[Router] Failed to reach Admin Bot: {e}")

        else:
            active_token = student_token if (student_token and "YOUR_" not in student_token) else admin_token
            if not active_token or "YOUR_" in active_token:
                return
            try:
                url = f"https://api.telegram.org/bot{active_token.strip()}/sendMessage"
                chat_id = self._get_dynamic_chat_id() or default_chat_id
                if chat_id and "YOUR_" not in str(chat_id):
                    payload = {"chat_id": str(chat_id).strip(), "text": msg_clean, "parse_mode": "HTML"}
                    response = requests.post(url, json=payload, timeout=10)

                    if response.status_code == 200:
                        print(f"[Router] Student Alert delivered via Student Bot for {target_id} (HTML).")
                    else:
                        print(f"[Telegram HTML Error] Falling back to Plain Text for {target_id}...")
                        plain_text_msg = re.sub(r'<[^>]+>', '', msg_clean)
                        fallback_payload = {"chat_id": str(chat_id).strip(), "text": plain_text_msg}
                        retry_resp = requests.post(url, json=fallback_payload, timeout=10)
                        if retry_resp.status_code == 200:
                            print(f"[Router] Student Alert delivered via Student Bot for {target_id} (Plain Text).")
                        else:
                            print(f"[Telegram Error] Could not deliver: {retry_resp.text}")
                else:
                    print(f"[Router] Alert dropped for {target_id}. No valid Chat ID found.")
            except Exception as e:
                print(f"[Router] Telegram Delivery Error: {e}")

    def agent_concierge(self):
        print("[Concierge] Analyzing trigger event and routing...")
        original_file = self.bb.state['target_file']
        user_request = self.bb.state['user_goal']

        req_lower = str(user_request).lower()
        domain_prefix = os.path.basename(original_file).split("_")[0] if "_" in os.path.basename(original_file) else "General"

        if "system boot" in req_lower or ("predictive calculus" in req_lower and "manual" not in req_lower):
            self.bb.update("domain", domain_prefix)
            self.bb.update("event_type", "SYSTEM_BOOT")
            self.bb.update("current_event", "intent_extracted")
            return
        elif "manual update" in req_lower:
            self.bb.update("domain", domain_prefix)
            self.bb.update("event_type", "MANUAL_UPDATE")
            self.bb.update("current_event", "intent_extracted")
            return

        is_hitl = "hitl_resolution" in req_lower or "manager override" in req_lower or "hitl_approve" in req_lower or "hitl_decline" in req_lower

        if is_hitl:
            self.bb.update("event_type", "HITL_RESOLUTION")
            print("[Concierge] Manager HITL Override detected. Pulling exact context from Queue...")
        else:
            self.bb.update("event_type", "USER_REQUEST")
            print("[Concierge] User Request detected. Syncing with Queue...")

        target_id = "UNKNOWN"
        id_match = re.search(r'hitl_(?:approve|decline)_([A-Za-z0-9_-]+)', req_lower)
        if id_match:
            target_id = id_match.group(1).upper()
        else:
            exact_match = re.search(r"TARGET_ENTITY_ID\s*=\s*([a-zA-Z0-9_]+)", str(user_request), re.IGNORECASE)
            if exact_match:
                target_id = exact_match.group(1).strip().upper()
            else:
                fallback_match = re.search(r'\b(?=.*[A-Za-z])(?=.*\d)[A-Za-z0-9_-]{7,20}\b', str(user_request))
                if fallback_match:
                    target_id = fallback_match.group(0).upper()

        recovered_dept = domain_prefix
        recovered_dates = []
        recovered_reason = ""
        recovered_student_name = "Student"
        db_synced = False

        try:
            watch_dir = os.path.dirname(original_file) or '.'
            db_files = glob.glob(os.path.join(watch_dir, "*.db"))
            req_dbs = [f for f in db_files if 'request' in os.path.basename(f).lower()]
            db_path = req_dbs[0] if req_dbs else (db_files[0] if db_files else None)

            if db_path and target_id != "UNKNOWN":
                conn = sqlite3.connect(db_path, timeout=5)
                conn.row_factory = sqlite3.Row
                c = conn.cursor()
                c.execute("SELECT * FROM universal_requests WHERE user_id = ? ORDER BY timestamp DESC LIMIT 1", (target_id,))
                row = c.fetchone()
                if row:
                    db_synced = True
                    keys = [k.lower() for k in row.keys()]

                    if 'department' in keys and row['department']: recovered_dept = row['department']
                    if 'student_name' in keys and row['student_name']: recovered_student_name = str(row['student_name'])

                    if 'dates_requested' in keys and row['dates_requested']:
                        raw_dates = str(row['dates_requested'])
                        clean_dates = raw_dates.replace('[', '').replace(']', '').replace("'", "").replace('"', '')
                        recovered_dates = [d.strip() for d in clean_dates.split(',') if d.strip()]

                    if 'reason' in keys and row['reason']:
                        recovered_reason = str(row['reason']).replace('[', '').replace(']', '')

                conn.close()
                print(f"[Concierge] Queue Memory Recovered for {target_id}: Dept {recovered_dept}")
        except Exception as e:
            print(f"[Concierge] Memory recovery failed: {e}")

        self.bb.update("domain", domain_prefix)
        self.bb.update("department", recovered_dept)

        if is_hitl:
            if original_file.endswith('.db'):
                watch_dir = os.path.dirname(original_file) or '.'
                excel_files = glob.glob(os.path.join(watch_dir, "*.xlsx"))
                for f in excel_files:
                    if recovered_dept.lower() in os.path.basename(f).lower():
                        self.bb.update("target_file", f)
                        print(f"[Concierge] HITL Target dynamically switched to Excel: {os.path.basename(f)}")
                        break

            self.bb.update("extracted_transaction", {
                "target_entity_id": target_id,
                "student_name": recovered_student_name,
                "department": recovered_dept,
                "dates_requested": recovered_dates,
                "reason": recovered_reason if recovered_reason else "Manager Override Command",
                "manager_command": user_request
            })
            self.bb.update("current_event", "flow3_evaluate")
            return
        else:
            if db_synced and recovered_dates and recovered_reason:
                print("[Concierge] Clean Queue Payload detected. Bypassing AI Parse.")
                self.bb.update("extracted_transaction", {
                    "target_entity_id": target_id,
                    "student_name": recovered_student_name,
                    "department": recovered_dept,
                    "dates_requested": recovered_dates,
                    "reason": recovered_reason,
                    "document_provided": "DOCUMENT ATTACHED: YES" in str(user_request).upper(),
                    "raw_system_payload": str(user_request)
                })
                self.bb.update("current_event", "flow3_evaluate")
                return
            else:
                print("[Concierge] Fallback: Engaging AI Parsing Agent...")
                parsed_data = self.transactional.parse_unstructured_request(user_request, recovered_dept)

                if not parsed_data.get("is_complete", False):
                    msg = parsed_data.get("missing_info_message", "Please provide more details.")
                    self._dispatch_enterprise_alert({"message": msg, "target_entity_id": target_id, "requires_hitl_buttons": False})
                    self.bb.update("current_event", "completed")
                    return

                self.bb.update("extracted_transaction", parsed_data.get("extracted_data", {}))
                self.bb.update("current_event", "flow3_evaluate")
                return

    def agent_data_engineer(self):
        print("[Data Engineer] Assembly Line Active...")
        target_file = self.bb.state['target_file']
        domain = self.bb.state['domain']
        event_type = self.bb.state['event_type']
        current_user_request = self.bb.state['user_goal']

        cache_dir = os.path.abspath("system_cache")
        os.makedirs(cache_dir, exist_ok=True)

        event_flow = "Flow3" if event_type in ["USER_REQUEST", "HITL_RESOLUTION"] else "Flow1_2"
        dynamic_cache_name = f"{domain}_{event_flow}_shrunk_policy.json"
        policy_cache_file = os.path.join(cache_dir, dynamic_cache_name)

        if os.path.exists(policy_cache_file):
            with open(policy_cache_file, 'r', encoding='utf-8') as f:
                shrunk_policy = f.read()
        else:
            raw_policy = self._get_dynamic_policy(target_file)
            if "No specific policy found" not in raw_policy:
                shrunk_policy = self.discovery.shrink_policy(raw_policy, domain)
                with open(policy_cache_file, 'w', encoding='utf-8') as f:
                    f.write(shrunk_policy)
            else:
                shrunk_policy = raw_policy

        self.bb.update("shrunk_policy", shrunk_policy)

        schema_cache_file = os.path.join(cache_dir, f"{domain}_schema_cache.json")
        focused_columns = ["ALL"]

        if os.path.exists(schema_cache_file):
            print("[Data Engineer] Loading Schema Map from local cache...")
            with open(schema_cache_file, 'r', encoding='utf-8') as f:
                focused_columns = json.load(f)
            self.bb.update("focused_columns", focused_columns)
        else:
            print("[Data Engineer] No schema cache found. Engaging Scout Agent...")
            schema_headers = self.bridge.get_schema_headers(target_file)
            scout_prompt = self.discovery.generate_scout_prompt(schema_headers, shrunk_policy, domain)
            raw_scout, _ = self.brain.think(scout_prompt, agent_role="scout")

            if raw_scout and raw_scout != "Offline":
                scout_json, _ = self.bridge.parse_architect_response(raw_scout)
                if scout_json and "focused_columns" in scout_json:
                    focused_columns = scout_json["focused_columns"]
                    self.bb.update("focused_columns", focused_columns)

                    with open(schema_cache_file, 'w', encoding='utf-8') as f:
                        json.dump(focused_columns, f)

        schema_map = self.bridge.get_funneled_schema(target_file, focused_columns, ghost_mode=True, user_request=current_user_request)
        self.bb.update("schema_context", schema_map)

        prompt = self.discovery.generate_coder_prompt(schema_map, domain, shrunk_policy)
        raw_response, _ = self.brain.think(prompt, agent_role="coder")

        if not raw_response or raw_response == "Offline":
            self.bb.update("current_event", "fatal_error")
            return

        json_patch, error = self.bridge.parse_architect_response(raw_response)

        if error:
            self.bb.update("error_trace", error)
            self.bb.update("current_event", "execution_failed")
        else:
            self.bb.update("json_patch", json_patch)
            self.bb.update("current_event", "patch_generated")

    def agent_actuator(self):
        print("[Actuator] Running sandbox execution...")
        target_file = self.bb.state['target_file']
        json_patch = self.bb.state['json_patch']

        if not json_patch:
            self.bb.update("current_event", "execution_failed")
            return

        success, message = self.actuator.apply_json_patch(
            target_file, json_patch, expected_context=self._get_expected_context()
        )

        if success:
            self.bb.update("current_event", "execution_success")
        else:
            if "PermissionError" in str(message):
                error_msg = " SYSTEM ALERT: Permission Denied. The Master Ledger file is currently open on a desktop. Please close it to allow AI synchronization."
                self._dispatch_enterprise_alert({"message": error_msg, "requires_hitl_buttons": False})
            self.bb.update("error_trace", message)
            self.bb.state['retry_count'] += 1
            self.bb.update("current_event", "execution_failed")

    def agent_fixer(self):
        if self.bb.state['retry_count'] > self.bb.state['max_retries']:
            self.bb.update("current_event", "fatal_error")
            return

        repair_response, _ = self.fixer.generate_repair_code(
            profile="Domain-Agnostic Cognitive Repair",
            schema_context=self.bb.state['schema_context'],
            error_feedback=self.bb.state['error_trace']
        )

        json_patch, error = self.bridge.parse_architect_response(repair_response)
        if error:
            self.bb.state['retry_count'] += 1
            self.bb.update("current_event", "execution_failed")
        else:
            self.bb.update("json_patch", json_patch)
            self.bb.update("current_event", "patch_generated")

    def _build_deterministic_audit_fallback(self, target_file):
        """
        100% DOMAIN-AGNOSTIC POLICY-RAG AUDITOR FALLBACK:
        Reads thresholds, status strings, and verbatim HTML templates dynamically from `shrunk_policy`
        (extracted from the active domain PDF) and maps any {Column_Name} placeholders from the sheet!
        """
        if not target_file.endswith(".xlsx") or not os.path.exists(target_file):
            return None

        sheets = pd.read_excel(target_file, sheet_name=None)
        master_sheet = list(sheets.keys())[-1]
        df = sheets[master_sheet]

        id_col = next((c for c in df.columns if any(k in c.lower() for k in ['id', 'roll', 'server', 'client', 'key', 'code'])), df.columns[0])
        perc_col = next((c for c in df.columns if any(k in c.lower() for k in ['percentage', 'rate', 'score', 'ratio'])), None)
        stat_col = next((c for c in df.columns if any(k in c.lower() for k in ['standing', 'status', 'state', 'tier'])), df.columns[-1])

        if not perc_col:
            return None

        shrunk_str = self.bb.state.get("shrunk_policy", "{}")
        try:
            policy_json = json.loads(shrunk_str) if isinstance(shrunk_str, str) else shrunk_str
        except Exception:
            policy_json = {}

        success_status = policy_json.get("success_metric", "Eligible")
        penalties = policy_json.get("penalty_metrics", ["Detained"])
        fail_status = penalties[-1] if penalties else "Violation"
        warn_status = penalties[0] if len(penalties) > 1 else fail_status
        templates = policy_json.get("telegram_templates", [])
        breach_template = templates[-1] if templates else "<b>POLICY VIOLATION ALERT</b>\n<b>ID:</b> {ID}\n<b>Metric:</b> {Metric}%"

        nums_found = []
        for t_obj in policy_json.get("thresholds", []):
            cond_str = str(t_obj.get("condition", ""))
            for m_num in re.findall(r'(\d+(?:\.\d+)?)\s*%', cond_str):
                nums_found.append(float(m_num))

        pass_thresh = max(nums_found) if nums_found else 75.0
        fail_thresh = min(nums_found) if len(nums_found) > 1 else pass_thresh

        excel_updates = []
        alerts = []

        for _, row in df.iterrows():
            row_dict = row.to_dict()
            entity_id = str(row[id_col]).replace(".0", "")
            val = float(row[perc_col]) if pd.notna(row[perc_col]) else 0.0

            if val >= pass_thresh:
                status_str = success_status
            elif val >= fail_thresh:
                status_str = warn_status
            else:
                status_str = fail_status

                alert_html = str(breach_template)
                for col_k, col_v in row_dict.items():
                    clean_v = str(col_v).replace(".0", "") if str(col_k) == id_col else str(col_v)
                    alert_html = re.sub(r'\{[^}]*' + re.escape(str(col_k)) + r'[^}]*\}', clean_v, alert_html, flags=re.IGNORECASE)
                alert_html = re.sub(r'\{[^}]*(ID|Roll|Server|Client)[^}]*\}', entity_id, alert_html, flags=re.IGNORECASE)
                alert_html = re.sub(r'\{[^}]*(Percentage|Rate|Score|Metric)[^}]*\}', str(val), alert_html, flags=re.IGNORECASE)

                alerts.append({
                    "notification_category": "policy_alert",
                    "target_entity_id": entity_id,
                    "cooldown_days": 30,
                    "message": alert_html
                })

            excel_updates.append({
                "sheet": master_sheet,
                "match_column": id_col,
                "match_value": entity_id,
                "update_column": stat_col,
                "new_value": status_str,
                "pass_condition": f"{val} >= {pass_thresh}",
                "status_if_pass": success_status,
                "status_if_fail": status_str
            })

        return {
            "thought_process": f"Audited all {len(df)} rows dynamically using policy thresholds (>={pass_thresh}% -> {success_status}).",
            "status": "violation" if alerts else "completed",
            "excel_updates": excel_updates,
            "alerts": alerts
        }

    def agent_auditor(self):
        print("[Auditor] Finalizing compliance report...")
        target_file = self.bb.state['target_file']
        domain = self.bb.state.get('domain', 'General')
        current_user_request = self.bb.state.get('user_goal')
        shrunk_policy = self.bb.state.get("shrunk_policy", "None")

        fresh_schema = self.bridge.get_funneled_schema(target_file, ["ALL"], ghost_mode=False, user_request=current_user_request)

        prompt = self.discovery.generate_auditor_prompt(fresh_schema, shrunk_policy, domain)
        report, _ = self.brain.think(prompt, agent_role="auditor")

        report_data, parse_err = self.bridge.parse_architect_response(report)

        expected_row_count = 0
        if target_file.endswith(".xlsx") and os.path.exists(target_file):
            try:
                xl = pd.ExcelFile(target_file)
                expected_row_count = len(pd.read_excel(target_file, sheet_name=xl.sheet_names[-1]))
            except Exception:
                pass

        if not report_data or len(report_data.get("excel_updates", [])) < expected_row_count:
            print(f"[Auditor Shield] LLM JSON truncated or incomplete ({len(report_data.get('excel_updates', [])) if report_data else 0}/{expected_row_count} rows). Engaging Deterministic Audit Recovery...")
            report_data = self._build_deterministic_audit_fallback(target_file)
            self.bb.update("compliance_report", json.dumps(report_data, indent=2))
        else:
            self.bb.update("compliance_report", str(report))

        self.logger.archive_mission(self.bb.state)

        try:
            if report_data:
                if "excel_updates" in report_data and report_data["excel_updates"]:
                    print(f"[Auditor] Committing {len(report_data['excel_updates'])} final policy statuses to ledger...")
                    self.actuator.apply_json_patch(
                        target_file, report_data, expected_context=self._get_expected_context()
                    )

                cache_dir = os.path.abspath("system_cache")
                os.makedirs(cache_dir, exist_ok=True)
                spam_cache_file = os.path.join(cache_dir, "alert_spam_cache.json")

                spam_cache = {}
                if os.path.exists(spam_cache_file):
                    try:
                        with open(spam_cache_file, "r") as f:
                            spam_cache = json.load(f)
                    except:
                        pass

                alerts_list = report_data.get("alerts", [])
                print(f"[Auditor] Processing {len(alerts_list)} violation alerts through Anti-Spam Shield...")
                for alert in alerts_list:
                    target_id = alert.get("target_entity_id", "UNKNOWN")
                    cooldown_seconds = alert.get("cooldown_days", 1) * 86400
                    now = time.time()

                    if target_id in spam_cache and (now - spam_cache.get(target_id, 0)) < cooldown_seconds:
                        print(f"[Spam Shield] Suppressing duplicate violation alert for {target_id}.")
                        continue

                    self._dispatch_enterprise_alert(alert)
                    spam_cache[target_id] = now

                with open(spam_cache_file, "w") as f:
                    json.dump(spam_cache, f, indent=2)

        except Exception as e:
            print(f"[Auditor] Post-processing error: {e}")

        self.bb.update("current_event", "completed")

    def agent_flow3_evaluator(self):
        print("[Evaluator] Comparing Request against Triangle of Truth...")
        target_file = self.bb.state['target_file']
        request_data = self.bb.state.get("extracted_transaction", {})
        domain = self.bb.state.get('domain', 'General')
        event_type = self.bb.state.get('event_type')

        raw_policy = self._get_dynamic_policy(target_file)

        if event_type == "HITL_RESOLUTION" or "MANAGER OVERRIDE" in str(request_data).upper():
            cmd_str = str(request_data.get("manager_command", request_data)).upper()
            decision = "Declined" if ("DECLIN" in cmd_str or "DENY" in cmd_str) else "Approved"
            _, dynamic_patch_str = self.transactional._extract_policy_threshold_and_patch(raw_policy)
            summary_row = self.bridge.get_global_metric_summary(target_file, request_data.get("target_entity_id"))
            perc_matches = re.findall(r'[A-Za-z0-9_]*(?:Percentage|Rate|Score|Ratio)["\']?\s*:\s*([0-9]+\.?[0-9]*)', str(summary_row), re.IGNORECASE)
            live_metric = perc_matches[-1] if perc_matches else "Verified"

            eval_result = {
                "decision": decision,
                "boolean_is_past_date": False,
                "boolean_is_math_failing": False,
                "database_patch_string": dynamic_patch_str if decision == "Approved" else "null",
                "extracted_context": {"actual_metric": str(live_metric), "is_retroactive": False, "escalation_action": "None"}
            }
            self.bb.update("flow3_eval_result", eval_result)
            self.bb.update("current_event", "flow3_execute")
            return

        cache_dir = os.path.abspath("system_cache")
        event_flow = "Flow3"
        dynamic_cache_name = f"{domain}_{event_flow}_shrunk_policy.json"
        policy_cache_file = os.path.join(cache_dir, dynamic_cache_name)

        if os.path.exists(policy_cache_file):
            with open(policy_cache_file, 'r', encoding='utf-8') as f:
                active_policy = f.read()
        else:
            print("[Evaluator] No Flow 3 cache found. Engaging Reader Agent...")
            if "No specific policy found" not in raw_policy:
                active_policy = self.discovery.shrink_policy(raw_policy, domain)
                with open(policy_cache_file, 'w', encoding='utf-8') as f:
                    f.write(active_policy)
            else:
                active_policy = raw_policy

        monthly_row = self.bridge.get_funneled_schema(target_file, ["ALL"], ghost_mode=False, user_request=json.dumps(request_data))
        summary_row = self.bridge.get_global_metric_summary(target_file, request_data.get("target_entity_id"))
        row_data = f"--- MONTHLY TRANSACTIONAL DATA ---\n{monthly_row}\n\n--- GLOBAL SUMMARY METRIC ---\n{summary_row}"

        eval_result = self.transactional.evaluate_transaction(request_data, row_data, raw_policy, domain)

        self.bb.update("flow3_eval_result", eval_result)
        self.bb.update("current_event", "flow3_execute")

    def agent_flow3_executor(self):
        print("[Executor] Generating Execution Plan for Flow 3...")
        eval_result = self.bb.state.get("flow3_eval_result", {})
        request_data = self.bb.state.get("extracted_transaction", {})
        target_file = self.bb.state['target_file']
        event_type = self.bb.state.get('event_type')

        is_override = (event_type == "HITL_RESOLUTION")
        pristine_raw_policy = self._get_dynamic_policy(target_file)

        plan = self.transactional.generate_execution_plan(eval_result, request_data, pristine_raw_policy, is_override)

        success, msg = self.actuator.apply_json_patch(
            target_file, plan, expected_context=self._get_expected_context()
        )
        if not success:
            print(f"[Flow 3 Executor] Actuator rejected plan: {msg}. Routing to Fixer...")
            self.bb.update("schema_context", self.bridge.get_schema_headers(target_file))
            self.bb.update("error_trace", msg)
            self.bb.state['retry_count'] += 1
            self.bb.update("current_event", "execution_failed")
            return

        for alert in plan.get("alerts", []):
            self._dispatch_enterprise_alert(alert)

        self.bb.update("compliance_report", json.dumps({"target_id": request_data.get("target_entity_id"), "decision": eval_result.get("decision")}))
        self.logger.archive_mission(self.bb.state)
        self.bb.update("current_event", "completed")

class MiddlewareEventLoop:
    def __init__(self):
        self.bb = SharedBlackboard()
        self.agents = UnifiedAgentCore(self.bb)
        self.cache_dir = os.path.abspath("system_cache")
        os.makedirs(self.cache_dir, exist_ok=True)
        self.lock_file = os.path.join(self.cache_dir, ".global_mission_lock")

    def run_mission(self, user_request, file_path):
        mission_start = time.time()
        try:
            with open(self.lock_file, 'w') as f:
                f.write("Locked")
            self.bb.reset()
            self.bb.update("user_goal", user_request)
            self.bb.update("target_file", file_path)
            self.bb.update("current_event", "user_request")

            while self.bb.state["current_event"] not in ["completed", "fatal_error"]:
                event = self.bb.state["current_event"]
                if event == "user_request": self.agents.agent_concierge()
                elif event == "intent_extracted": self.agents.agent_data_engineer()
                elif event == "patch_generated": self.agents.agent_actuator()
                elif event == "execution_failed": self.agents.agent_fixer()
                elif event == "execution_success": self.agents.agent_auditor()
                elif event == "flow3_evaluate": self.agents.agent_flow3_evaluator()
                elif event == "flow3_execute": self.agents.agent_flow3_executor()
                time.sleep(0.05)

            self.bb.update("mission_latency_sec", round(time.time() - mission_start, 3))
            return self.bb.state
        finally:
            if os.path.exists(self.lock_file):
                try:
                    os.remove(self.lock_file)
                except OSError:
                    pass
