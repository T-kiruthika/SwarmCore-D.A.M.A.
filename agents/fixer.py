import re
import os
import json

class FixerAgent:
    """
    PASS 10: Autonomous Cognitive & Deterministic Schema/Context Repair Agent (V6.0).
    Repairs malformed JSON syntax, re-binds drifted column headers to valid worksheet
    columns from the funneled schema, and enforces Blackboard primary-key target locks.
    """
    def __init__(self, brain=None):
        self.brain = brain
        self.max_retries = 3

    def generate_repair_code(self, profile, schema_context, error_feedback):
        """Domain-Agnostic LLM Cognitive Repair for JSON Formatters."""
        prompt = f"""
        ACT AS: Senior JSON Architect & Error Recovery Specialist.
        ERROR FEEDBACK: {error_feedback}
        FUNNELED SCHEMA: {schema_context}

        MISSION:
        The previous JSON patch failed to apply to the legacy system.
        Analyze the error and generate a REPAIRED JSON Diff Patch.

        CRITICAL RULES:
        1. NO PYTHON: Do not write execution scripts.
        2. STRICT JSON: You MUST use double quotes for keys (e.g., "sheet" not 'sheet').
        3. EXACT MATCHING: Ensure `match_column`, `target_entity_id`, and date columns exactly match the schema and session context.

        EXPECTED OUTPUT FORMAT:
        ```json
        {{
            "excel_updates": [
                {{
                    "sheet": "Sheet_Name",
                    "match_column": "Col_Name",
                    "match_value": "Value",
                    "update_column": "Col_Name",
                    "new_value": 100
                }}
            ]
        }}
        ```
        """
        if self.brain:
            response, provider = self.brain.think(prompt, agent_role="fixer")
            return response, provider
        return None, "Offline"

    def repair_patch_with_context(self, broken_patch, error_feedback, expected_context, schema_headers_str, requested_dates=None):
        """
        DETERMINISTIC BLACKBOARD TRACEBACK RECOVERY:
        Inspects the exact error trace from SandboxActuator ([SEMANTIC_WRONG_TARGET] or
        [SCHEMA_DRIFT_MISMATCH]), cross-references SharedBlackboard's `expected_context`
        and LegacyBridge's `schema_headers_str`, and dynamically repairs the patch.
        """
        if not isinstance(broken_patch, dict):
            return None

        repaired = json.loads(json.dumps(broken_patch))
        err_up = str(error_feedback).upper()

        if "SEMANTIC_WRONG_TARGET" in err_up and isinstance(expected_context, dict):
            locked_id = str(expected_context.get("expected_entity_id", "")).strip()
            if locked_id and locked_id not in ["UNKNOWN", "None", ""]:
                for patch in repaired.get("excel_micro_patches", []):
                    patch["target_entity_id"] = locked_id
                for db_up in repaired.get("db_updates", []):
                    if "target_entity_id" in db_up:
                        db_up["target_entity_id"] = locked_id
                    if "match_value" in db_up:
                        db_up["match_value"] = locked_id
                for ex_up in repaired.get("excel_updates", []):
                    if ex_up.get("match_value") != "ALL_ROWS":
                        ex_up["match_value"] = locked_id

        if "SCHEMA_DRIFT" in err_up and schema_headers_str:
            try:
                schema_dict = json.loads(schema_headers_str) if isinstance(schema_headers_str, str) else schema_headers_str
            except Exception:
                schema_dict = {}

            all_valid_cols = []
            valid_time_cols = []
            for cols in schema_dict.values():
                for c in cols:
                    c_str = str(c).strip()
                    all_valid_cols.append(c_str)
                    if re.match(r'^\d{2}-[A-Za-z]{3}$', c_str):
                        valid_time_cols.append(c_str)

            target_col = None
            if requested_dates:
                for d in requested_dates:
                    if d in all_valid_cols:
                        target_col = d
                        break
            if not target_col and valid_time_cols:
                target_col = valid_time_cols[-1]

            if target_col:
                for patch in repaired.get("excel_micro_patches", []):
                    old_updates = patch.get("updates", {})
                    if isinstance(old_updates, dict):
                        new_updates = {}
                        for col_k, val_v in old_updates.items():
                            if col_k not in all_valid_cols:
                                new_updates[target_col] = val_v
                            else:
                                new_updates[col_k] = val_v
                        patch["updates"] = new_updates

        return repaired
