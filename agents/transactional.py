import os
import glob
import json
import re
import ast
from datetime import datetime

class TransactionalAgent:
    """
    FLOW 3: The Transactional Micro-Agent Pipeline (V8.0 - 100% Universal Domain-Agnostic & Policy-RAG Driven).
    Works seamlessly across EDU, IT, FIN, HOS, HR, or any custom domain PDF + Excel/SQLite schema.
    """
    def __init__(self, brain=None):
        self.brain = brain

    def _repair_and_parse_json(self, raw_str):
        if not raw_str or raw_str == "Offline":
            return None

        clean = str(raw_str).replace("```json", "").replace("```", "").strip()
        s_idx = clean.find("{")
        if s_idx != -1:
            clean = clean[s_idx:]

        try:
            return json.loads(clean)
        except Exception:
            pass

        stack = []
        in_str = False
        esc = False
        repaired_chars = []

        for ch in clean:
            if esc:
                repaired_chars.append(ch)
                esc = False
                continue
            if ch == '\\':
                repaired_chars.append(ch)
                esc = True
                continue
            if ch == '"':
                in_str = not in_str
                repaired_chars.append(ch)
                continue
            if not in_str:
                if ch in '{[':
                    stack.append('}' if ch == '{' else ']')
                    repaired_chars.append(ch)
                elif ch in '}]':
                    while stack and stack[-1] != ch and ch == ']':
                        repaired_chars.append(stack.pop())
                    if stack and stack[-1] == ch:
                        stack.pop()
                    repaired_chars.append(ch)
                else:
                    repaired_chars.append(ch)
            else:
                if ch == '\n':
                    repaired_chars.append('\\n')
                elif ch == '\r':
                    continue
                elif ch == '\t':
                    repaired_chars.append(' ')
                else:
                    repaired_chars.append(ch)

        if in_str:
            repaired_chars.append('"')
        while stack:
            repaired_chars.append(stack.pop())

        balanced_str = "".join(repaired_chars)
        balanced_str = re.sub(r',\s*([\}\]])', r'\1', balanced_str)

        try:
            return json.loads(balanced_str)
        except Exception:
            try:
                parsed_ast = ast.literal_eval(balanced_str)
                if isinstance(parsed_ast, dict):
                    return parsed_ast
            except Exception:
                pass
        return None

    def _extract_policy_threshold_and_patch(self, policy_text):
        """
        UNIVERSAL POLICY THRESHOLD & PATCH EXTRACTOR:
        Supports percentage thresholds (>= 75.0%, < 98%), integer scores (Credit_Score >= 700),
        and currency/numeric limits ($50,000), plus any domain's positive patch string ('L', 'OK', 'Maintenance', 'Approved').
        """
        threshold = None
        patch_str = "Approved"

        if policy_text:

            pct_matches = re.findall(r'(?:>=|<=|<|>|≥|≤)\s*(\d+(?:\.\d+)?)\s*%', str(policy_text))
            if pct_matches:
                try:
                    threshold = max(float(x) for x in pct_matches)
                except ValueError:
                    pass
            else:

                num_matches = re.findall(r'(?:>=|<=|<|>|≥|≤)\s*\$?\s*(\d+(?:,\d{3})*(?:\.\d+)?)', str(policy_text))
                valid_nums = [float(x.replace(',', '')) for x in num_matches if float(x.replace(',', '')) >= 10.0]
                if valid_nums:
                    threshold = valid_nums[0]

            patch_matches = re.findall(
                r'(?:patch string is|strictly|database_patch_string["\']?\s*:\s*)\s*["\']([A-Za-z0-9_ -]{1,20})["\']',
                str(policy_text),
                re.IGNORECASE
            )
            for pm in patch_matches:
                if pm.strip().lower() not in ["null", "none", "reject"]:
                    patch_str = pm.strip()
                    break

        return threshold, patch_str

    def _extract_template_from_policy(self, policy_text, decision_clean, is_manual_override=False, is_retro=False):
        """
        UNIVERSAL POLICY-RAG TEMPLATE EXTRACTOR (Works for ANY Domain PDF):
        Extracts [TEMPLATE ...] blocks from the active policy PDF regardless of numbering or HTML tags.
        """
        if not policy_text or "No specific policy found" in str(policy_text):
            return f"<b>TRANSACTION STATUS: {decision_clean.upper()}</b>\n<b>ID:</b> {{ID}}\n<b>Reason:</b> {{Reason}}"

        pattern = r'\[TEMPLATE[^\n\]]*:([^\n\]]+)\][ \t]*\r?\n[ \t]*((?:<b>|[^\n\[])+.*?)(?=\[TEMPLATE[^\n\]]*:|\-\-\-\s*POLICY DOCUMENT END|\Z)'
        matches = re.findall(pattern, str(policy_text), re.DOTALL | re.IGNORECASE)

        if not matches:
            try:
                shrunk = json.loads(policy_text)
                templates = shrunk.get("telegram_templates", [])
                if templates:
                    return templates[0]
            except Exception:
                pass
            return f"<b>TRANSACTION STATUS: {decision_clean.upper()}</b>\n<b>ID:</b> {{ID}}\n<b>Reason:</b> {{Reason}}"

        target_keywords = []
        if decision_clean == "Missing Information":
            target_keywords = ["DOCUMENT", "DEMAND", "UPLOAD", "VERIFICATION", "MISSING", "PROOF", "DIAGNOSTIC"]
        elif is_manual_override and decision_clean == "Approved":
            target_keywords = ["MANAGER APPROVED", "EXECUTIVE OVERRIDE", "CIO_APPROVED", "CIO APPROVED", "OVERRIDE APPROVED"]
        elif is_manual_override and decision_clean == "Declined":
            target_keywords = ["DECLINE", "DENIAL", "CIO_DECLINED", "REJECT"]
        elif decision_clean == "Pending Audit" and is_retro:
            target_keywords = ["RETROACTIVE", "PAST", "HISTORICAL"]
        elif decision_clean == "Pending Audit":
            target_keywords = ["HITL", "OVERRIDE REQUEST", "LOW", "MANAGER", "CIO", "ESCALAT", "REVIEW"]
        elif decision_clean == "Approved":
            target_keywords = ["AUTO-APPROVAL", "TIER 1", "APPROVED", "SAFE", "AUTHORIZED", "COMPLIANT"]
        else:
            target_keywords = ["DECLINE", "REJECT", "VIOLATION", "DENIED"]

        for kw in target_keywords:
            for title, body in matches:
                if kw in title.upper():
                    clean_body = re.sub(r'\[PAGE\s*\d+\]', '', body, flags=re.IGNORECASE)
                    clean_body = re.sub(r'\-*\s*PAGE\s*\d+\s*\-*', '', clean_body, flags=re.IGNORECASE).strip()
                    return clean_body

        if decision_clean == "Declined":
            return (
                f"<b> REQUEST DECLINED</b>\n"
                f"<b>Entity:</b> {{Name}} ({{ID}})\n"
                f"<b>Group/Dept:</b> {{Department}}\n"
                f"<b>Target Dates/Keys:</b> {{Dates_Requested}}\n"
                f"<b>Reason:</b> {{Reason_Description}}\n"
                f"<b>Status:</b> This request was reviewed and DECLINED per policy/executive decision. No ledger changes were made."
            )

        fallback_body = re.sub(r'\[PAGE\s*\d+\]', '', matches[0][1], flags=re.IGNORECASE).strip()
        return fallback_body

    def _populate_template_variables(self, template_text, entity_name, target_id, domain_group, keys_str, request_reason, real_metric, extra_vars=None):
        """Universal variable binder: maps any {Bracket_Placeholder} from any domain's PDF template."""
        msg = str(template_text)
        msg = re.sub(r'\[PAGE\s*\d+\]', '', msg, flags=re.IGNORECASE).strip()
        msg = re.sub(r'\{Projected_Semester[\s_]*Percentage[\s\)\}]*%', f'{real_metric}%', msg, flags=re.IGNORECASE)

        if isinstance(extra_vars, dict):
            for bracket_key, mapped_value in extra_vars.items():
                clean_key = bracket_key.replace('{', '').replace('}', '').strip()
                pattern = r'\{[^}\n]*' + re.escape(clean_key) + r'[^}\n]*[\}\)]'
                msg = re.sub(pattern, str(mapped_value), msg, flags=re.IGNORECASE)

        msg = re.sub(r'\{[^}\n]*(Name|Entity|Host|Company|Student|Client|Patient)[^}\n]*[\}\)]', str(entity_name), msg, flags=re.IGNORECASE)
        msg = re.sub(r'\{[^}\n]*(ID|Roll|Server|Client_ID|Code|Key)[^}\n]*[\}\)]', str(target_id), msg, flags=re.IGNORECASE)
        msg = re.sub(r'\{[^}\n]*(Dept|Department|Cluster|Group|Division)[^}\n]*[\}\)]', str(domain_group), msg, flags=re.IGNORECASE)
        msg = re.sub(r'\{[^}\n]*(Date|Dates|Window|Period|Item)[^}\n]*[\}\)]', str(keys_str), msg, flags=re.IGNORECASE)
        msg = re.sub(r'\{[^}\n]*(Reason|Description|Context|Justification)[^}\n]*[\}\)]', str(request_reason), msg, flags=re.IGNORECASE)
        msg = re.sub(r'\{[^}\n]*(Percentage|Score|Metric|Rate|Uptime|Debt|Balance)[^}\n]*[\}\)]', str(real_metric), msg, flags=re.IGNORECASE)
        return msg

    def _normalize_decision(self, raw_decision, escalation_action="", is_past=False, is_failing=False, is_manual_override=False, doc_provided=False):
        d_up = (str(raw_decision) + " " + str(escalation_action)).upper().strip()

        if is_manual_override:
            if any(k in d_up for k in ["DECLIN", "DENY", "REJECT"]):
                return "Declined"
            return "Approved"

        if not doc_provided:
            if any(k in d_up for k in ["DEMAND DOCUMENT", "MISSING", "DOCUMENT REQUIRED", "UPLOAD", "PAPERCLIP", "CERTIFICATE", "PROOF", "DIAGNOSTIC"]):
                return "Missing Information"

        if is_past or is_failing:
            if any(k in d_up for k in ["DECLIN", "REJECT"]):
                return "Declined"
            return "Pending Audit"

        if doc_provided and any(k in d_up for k in ["DEMAND DOCUMENT", "MISSING", "DOCUMENT", "UPLOAD", "PAPERCLIP"]):
            return "Approved"

        if any(k in d_up for k in ["PENDING", "TRIGGER", "OVERRIDE", "HALT", "AUDIT", "REVIEW", "ESCALAT"]):
            return "Pending Audit"
        if any(k in d_up for k in ["DECLIN", "REJECT", "DENIED", "DENY", "VIOLATION"]):
            return "Declined"
        if any(k in d_up for k in ["APPROV", "AUTHORIZ", "OK", "ELIGIBLE", "EXCUSED", "NONE", "COMPLIANT"]):
            return "Approved"

        return "Pending Audit"

    def parse_unstructured_request(self, user_message, domain):
        forced_id = None
        match = re.search(r"TARGET_ENTITY_ID\s*=\s*([a-zA-Z0-9_]+)", user_message)
        if match:
            forced_id = match.group(1).strip()

        is_bot_chat = "source: 'bot_chat'" in str(user_message).lower()
        doc_attached = ("DOCUMENT ATTACHED: YES" in str(user_message).upper()) or ("LATE UPLOAD RECEIVED" in str(user_message).upper())

        prompt = f"""
        ACT AS: Ingestion Gatekeeper.
        DOMAIN: {domain}
        INCOMING PAYLOAD: "{user_message}"

        EXPECTED OUTPUT FORMAT (STRICT JSON ONLY):
        {{
            "intent_type": "NEW_REQUEST" | "INQUIRY",
            "is_complete": true_or_false,
            "missing_info_message": "...",
            "extracted_data": {{
                "target_entity_id": "EXTRACT_ID_IF_FOUND",
                "entity_name": "Extract name, else 'Unknown'",
                "domain_group": "{domain}",
                "target_keys": ["Extract requested dates, months, or target items"],
                "reason_or_context": "Extract the EXACT raw reason word-for-word. DO NOT summarize.",
                "classification_tier": "Extract any mentioned Tier, Category, or Level (e.g., 'Tier 2', 'Category III'). If none, output 'Not specified'.",
                "document_provided": {str(doc_attached).lower()}
            }}
        }}
        """
        if self.brain:
            response, _ = self.brain.think(prompt, agent_role="concierge")
            parsed = self._repair_and_parse_json(response)
            if parsed:
                if forced_id:
                    if "extracted_data" not in parsed:
                        parsed["extracted_data"] = {}
                    parsed["extracted_data"]["target_entity_id"] = forced_id
                    parsed["is_complete"] = True
                if "extracted_data" in parsed:
                    parsed["extracted_data"]["document_provided"] = doc_attached
                if is_bot_chat:
                    parsed["intent_type"] = "INQUIRY"
                    parsed["is_complete"] = True
                return parsed
        return {"is_complete": False, "missing_info_message": "System error."}

    def evaluate_transaction(self, request_data, excel_row_data, policy_text, domain):
        current_time = datetime.now()
        is_retroactive_python = False

        doc_provided = (
            bool(request_data.get("document_provided", False))
            or ("LATE UPLOAD RECEIVED" in str(request_data).upper())
            or ("DOCUMENT ATTACHED: YES" in str(request_data).upper())
        )
        request_data["document_provided"] = doc_provided

        if doc_provided and "raw_system_payload" in request_data:
            request_data["raw_system_payload"] = str(request_data["raw_system_payload"]).replace(
                "DOCUMENT ATTACHED: NO", "DOCUMENT ATTACHED: YES"
            )

        raw_keys = request_data.get('target_keys', request_data.get('dates_requested', []))
        if isinstance(raw_keys, str):
            target_keys = [k.strip() for k in raw_keys.split(',') if k.strip()]
        else:
            target_keys = []
            for k in raw_keys:
                for sub_k in str(k).split(','):
                    if sub_k.strip():
                        target_keys.append(sub_k.strip())

        for key in target_keys:
            try:
                clean_date = str(key).strip().replace("'", "").replace('"', '')
                parsed_date = None
                for fmt in ("%d-%b", "%d %B", "%d-%B", "%d %b", "%d %B %Y", "%d-%m-%Y"):
                    try:
                        parsed_date = datetime.strptime(clean_date, fmt)
                        if parsed_date.year == 1900:
                            parsed_date = parsed_date.replace(year=current_time.year)
                        break
                    except ValueError:
                        pass

                if parsed_date and parsed_date.date() < current_time.date():
                    is_retroactive_python = True
                    break
            except Exception:
                pass

        real_metric = "Unknown"
        try:
            if excel_row_data:
                perc_matches = re.findall(
                    r'[A-Za-z0-9_]*(?:Percentage|Rate|Score|Ratio|Uptime|Balance|Debt|Amount)["\']?\s*:\s*([0-9]+\.?[0-9]*)',
                    str(excel_row_data),
                    re.IGNORECASE
                )
                if perc_matches:
                    real_metric = perc_matches[-1]
                else:
                    nums = re.findall(r'\b\d+\.\d+\b|\b\d+\b', str(excel_row_data))
                    if nums:
                        real_metric = nums[-1]
        except Exception:
            pass

        policy_threshold, default_patch_str = self._extract_policy_threshold_and_patch(policy_text)
        is_math_failing_python = False
        try:
            if real_metric != "Unknown" and policy_threshold is not None:
                if float(real_metric) < float(policy_threshold):
                    is_math_failing_python = True
        except Exception:
            pass

        prompt = f"""
        ACT AS: Strict Policy Adjudicator.
        DOMAIN: {domain}
        CURRENT REAL-WORLD SYSTEM DATE: {current_time.strftime('%d-%b-%Y')}

        [SYSTEM OVERRIDES & EXTRACTED FACTS]
        - RETROACTIVE/PAST DATE: {is_retroactive_python}
        - DOCUMENT PROVIDED (PROOF ALREADY UPLOADED): {doc_provided}
        - TARGET METRIC (EVALUATE THIS NUMBER): {real_metric}
        - MATH FAILING (< POLICY THRESHOLD {policy_threshold}): {is_math_failing_python}

        --- REQUEST DATA (USER INPUT) ---
        {json.dumps(request_data, indent=2)}

        --- LIVE DATA (EXCEL ROW) ---
        {excel_row_data}

        --- POLICY LOGIC GATES ---
        {policy_text}

        CRITICAL ADJUDICATION RULES (OBEY OR FAIL):
        1. THE MATH LOCK: Compare TARGET METRIC ({real_metric}) against the policy's numerical threshold ({policy_threshold}). If it violates the threshold, set "boolean_is_math_failing": true.
        2. DOCUMENT VERIFICATION RULE (CRITICAL):
           - IF [DOCUMENT PROVIDED] is False AND the request category/reason/tier requires supporting proof per the policy: Output "decision": "Missing Information" and "escalation_action": "Demand Document".
           - IF [DOCUMENT PROVIDED] is True: The supporting document has ALREADY been uploaded and verified! You are STRICTLY FORBIDDEN from outputting "Demand Document" or "Missing Information"! Instead:
             * Path A (Math Safe & Not Retroactive & No Restricted Executive Tier): Output "decision": "Approved" and "escalation_action": "None".
             * Path B (Math Failing < Threshold OR Retroactive Past Date OR Executive Override Required by Tier): Output "decision": "Pending Audit" and "escalation_action": "Trigger Manager Override Buttons".
        3. RETROACTIVE CHECK: If RETROACTIVE/PAST DATE is True, set "boolean_is_past_date": true and set "decision": "Pending Audit".

        EXPECTED JSON:
        {{
            "thought_process": "State: [Rule Matched], [DOCUMENT PROVIDED={doc_provided}], and [TARGET METRIC={real_metric} vs Threshold={policy_threshold}].",
            "boolean_is_past_date": {str(is_retroactive_python).lower()},
            "boolean_is_math_failing": {str(is_math_failing_python).lower()},
            "decision": "<Approved | Pending Audit | Missing Information | Declined>",
            "database_patch_string": "{default_patch_str}",
            "extracted_context": {{"escalation_action": "<None | Demand Document | Trigger Manager Override Buttons>", "actual_metric": "{real_metric}", "document_provided": {str(doc_provided).lower()}}}
        }}
        """
        if self.brain:
            response, _ = self.brain.think(prompt, agent_role="evaluator")
            parsed = self._repair_and_parse_json(response)
            if isinstance(parsed, dict):
                is_past = bool(parsed.get("boolean_is_past_date", False)) or is_retroactive_python
                is_failing = bool(parsed.get("boolean_is_math_failing", False)) or is_math_failing_python
                esc_action = ""
                if isinstance(parsed.get("extracted_context"), dict):
                    esc_action = str(parsed["extracted_context"].get("escalation_action", ""))

                norm_decision = self._normalize_decision(
                    parsed.get("decision", "Pending Audit"),
                    escalation_action=esc_action,
                    is_past=is_past,
                    is_failing=is_failing,
                    is_manual_override=False,
                    doc_provided=doc_provided
                )
                parsed["decision"] = norm_decision
                parsed["boolean_is_past_date"] = is_past
                parsed["boolean_is_math_failing"] = is_failing

                raw_patch_str = str(parsed.get("database_patch_string", default_patch_str)).strip()
                if "UPDATE " in raw_patch_str.upper() or len(raw_patch_str) > 25 or raw_patch_str.lower() in ["null", "none", ""]:
                    raw_patch_str = default_patch_str if norm_decision == "Approved" else "null"
                parsed["database_patch_string"] = raw_patch_str

                if "extracted_context" not in parsed or not isinstance(parsed["extracted_context"], dict):
                    parsed["extracted_context"] = {}
                parsed["extracted_context"]["actual_metric"] = str(real_metric)
                parsed["extracted_context"]["is_retroactive"] = is_past
                parsed["extracted_context"]["document_provided"] = doc_provided
                return parsed

        fallback_decision = "Pending Audit" if (is_retroactive_python or is_math_failing_python) else "Approved"
        return {
            "decision": fallback_decision,
            "boolean_is_past_date": is_retroactive_python,
            "boolean_is_math_failing": is_math_failing_python,
            "database_patch_string": default_patch_str if fallback_decision == "Approved" else "null",
            "extracted_context": {"actual_metric": str(real_metric), "is_retroactive": is_retroactive_python, "document_provided": doc_provided}
        }

    def generate_execution_plan(self, evaluation_result, request_data, policy_text, is_manual_override=False):
        is_retro = evaluation_result.get('extracted_context', {}).get('is_retroactive', False)
        is_failing = evaluation_result.get('boolean_is_math_failing', False)
        esc_action = evaluation_result.get('extracted_context', {}).get('escalation_action', '')
        doc_provided = (
            is_manual_override
            or bool(request_data.get("document_provided", False))
            or bool(evaluation_result.get('extracted_context', {}).get('document_provided', False))
            or ("LATE UPLOAD RECEIVED" in str(request_data).upper())
            or ("DOCUMENT ATTACHED: YES" in str(request_data).upper())
        )

        raw_keys = request_data.get('target_keys', request_data.get('dates_requested', []))
        date_list = []
        if isinstance(raw_keys, list):
            for k in raw_keys:
                for sub_k in str(k).split(','):
                    clean_d = sub_k.replace("'", "").replace('"', '').strip()
                    if clean_d:
                        date_list.append(clean_d)
        else:
            for sub_k in str(raw_keys).replace('[', '').replace(']', '').split(','):
                clean_d = sub_k.replace("'", "").replace('"', '').strip()
                if clean_d:
                    date_list.append(clean_d)

        decision_clean = self._normalize_decision(
            evaluation_result.get('decision', 'Pending Audit'),
            escalation_action=esc_action,
            is_past=is_retro,
            is_failing=is_failing,
            is_manual_override=is_manual_override,
            doc_provided=doc_provided
        )

        target_id = str(request_data.get('target_entity_id', 'UNKNOWN')).strip()
        entity_name = request_data.get('entity_name', request_data.get('student_name', 'User'))
        domain_group = request_data.get('domain_group', request_data.get('department', 'General'))
        request_reason = request_data.get('reason_or_context', request_data.get('reason', 'Not provided'))
        real_metric = evaluation_result.get('extracted_context', {}).get('actual_metric', 'Unknown')
        keys_str = ", ".join(date_list) if date_list else "Requested Date"

        _, default_patch_str = self._extract_policy_threshold_and_patch(policy_text)
        db_patch_string = str(evaluation_result.get('database_patch_string', default_patch_str)).strip()
        if "UPDATE " in db_patch_string.upper() or len(db_patch_string) > 20 or db_patch_string.lower() in ["null", "none", ""]:
            db_patch_string = default_patch_str if decision_clean == "Approved" else "null"

        exact_pdf_template = self._extract_template_from_policy(
            policy_text, decision_clean, is_manual_override=is_manual_override, is_retro=is_retro
        )

        prompt = f"""
        ACT AS: Autonomous Transaction Variable Mapper.
        OFFICIAL DECISION: {decision_clean}
        REQUIRED DB PATCH: {db_patch_string}

        --- RAW CONTEXT ---
        Entity ID: {target_id}
        Name: {entity_name}
        Domain/Group: {domain_group}
        Target Keys/Dates: {keys_str}
        Metric/Score: {real_metric}
        Reason: {request_reason}

        --- SELECTED POLICY TEMPLATE ---
        {exact_pdf_template}

        MISSION:
        Map the bracketed variables in [SELECTED POLICY TEMPLATE] to the values in [RAW CONTEXT].
        Output strict JSON:
        {{
            "template_variables": {{
                "Bracket_Name": "Mapped Value"
            }}
        }}
        """
        extra_vars = {}
        if self.brain:
            response, _ = self.brain.think(prompt, agent_role="coder")
            parsed_vars = self._repair_and_parse_json(response)
            if isinstance(parsed_vars, dict):
                extra_vars = parsed_vars.get("template_variables", parsed_vars)

        populated_msg = self._populate_template_variables(
            exact_pdf_template, entity_name, target_id, domain_group, keys_str, request_reason, real_metric, extra_vars=extra_vars
        )

        excel_micro_patches = []
        if decision_clean == "Approved" and date_list and db_patch_string.lower() not in ["null", "none", ""]:
            excel_micro_patches.append({
                "target_entity_id": target_id,
                "updates": {d: db_patch_string for d in date_list}
            })

        needs_hitl = (decision_clean == "Pending Audit") and (not is_manual_override)

        print(f"[Executor] Policy-RAG Execution Plan verified for {target_id} (Decision: {decision_clean} | Doc Provided: {doc_provided} | HITL Buttons: {needs_hitl}).")
        return {
            "db_updates": [{
                "table": "universal_requests",
                "target_entity_id": target_id,
                "update_data": {"status": decision_clean}
            }],
            "excel_micro_patches": excel_micro_patches,
            "alerts": [{
                "target_entity_id": target_id,
                "role": "Admin" if needs_hitl else "Requester",
                "notification_category": "missing_document" if decision_clean == "Missing Information" else ("HITL_Override" if needs_hitl else "status_update"),
                "message": populated_msg,
                "requires_hitl_buttons": needs_hitl
            }]
        }
