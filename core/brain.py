import os
import requests
import time
import random
from dotenv import load_dotenv

load_dotenv(override=True)

class ResilientBrain:
    """
    The Swarm Router 6.2 (100% Free-Tier Verified + 8192 Token Output Ceiling for 40-Row Audits).
    """
    TELEMETRY_LOG = []

    def __init__(self):
        self.keys = {
            "groq": os.getenv("GROQ_API_KEY"),
            "cloudflare": os.getenv("CLOUDFLARE_API_KEY"),
            "google_1": os.getenv("GOOGLE_API_KEY_1") or os.getenv("GOOGLE_API_KEY"),
            "ollama_cloud": os.getenv("OLLAMA_CLOUD_KEY") or os.getenv("OLLAMA_API_KEY"),
            "mistral": os.getenv("MISTRAL_API_KEY"),
            "cohere": os.getenv("COHERE_API_KEY"),
            "openrouter": os.getenv("OPENROUTER_API_KEY"),
            "zai": os.getenv("ZAI_API_KEY"),
            "plugsky": os.getenv("PLUGSKY_API_KEY"),
            "llm7": os.getenv("LLM7_API_KEY"),
            "finalrouter": os.getenv("FINALROUTER_API_KEY"),
            "freeai": os.getenv("FREEAI_API_KEY"),
            "airforce": os.getenv("AIRFORCE_API_KEY"),
            "kilo": os.getenv("KILO_API_KEY"),
            "agnes": os.getenv("AGNES_API_KEY"),
            "requesty": os.getenv("REQUESTY_API_KEY"),
            "anyapi": os.getenv("ANYAPI_API_KEY"),
            "sambanova": os.getenv("SAMBANOVA_API_KEY"),
            "aion": os.getenv("AION_API_KEY"),
        }

        self.urls = {
            "groq": "https://api.groq.com/openai/v1/chat/completions",
            "google_1": "https://generativelanguage.googleapis.com",
            "ollama_cloud": os.getenv("OLLAMA_CLOUD_URL", "https://ollama.com/v1/chat/completions"),
            "mistral": "https://api.mistral.ai/v1/chat/completions",
            "cohere": "https://api.cohere.com/v2/chat",
            "openrouter": "https://openrouter.ai/api/v1/chat/completions",
            "zai": os.getenv("ZAI_BASE_URL", "https://api.z.ai/api/paas/v4/chat/completions"),
            "plugsky": os.getenv("PLUGSKY_BASE_URL", "https://api.plugsky.com/v1/chat/completions"),
            "llm7": "https://api.llm7.io/v1/chat/completions",
            "finalrouter": os.getenv("FINALROUTER_BASE_URL", "https://api.finalrouter.com/v1/chat/completions"),
            "freeai": os.getenv("FREEAI_BASE_URL", "https://api.free.ai/v1/chat/completions"),
            "airforce": os.getenv("AIRFORCE_BASE_URL", "https://api.airforce/v1/chat/completions"),
            "kilo": os.getenv("KILO_BASE_URL", "https://api.kilo.ai/v1/chat/completions"),
            "agnes": os.getenv("AGNES_BASE_URL", "https://api.agnes.ai/v1/chat/completions"),
            "requesty": "https://router.requesty.ai/v1/chat/completions",
            "anyapi": os.getenv("ANYAPI_BASE_URL", "https://api.anyapi.ai/v1/chat/completions"),
            "sambanova": "https://api.sambanova.ai/v1/chat/completions",
            "aion": "https://api.aionlabs.ai/v1/chat/completions",
        }

    def _record_telemetry(self, role, provider_name, latency_sec, prompt_text, response_text, status, retries):
        est_prompt_tokens = max(1, len(str(prompt_text)) // 4)
        est_completion_tokens = max(1, len(str(response_text)) // 4) if response_text else 0
        self.TELEMETRY_LOG.append({
            "timestamp": time.time(),
            "role": role,
            "provider": provider_name,
            "latency_sec": round(latency_sec, 4),
            "prompt_tokens": est_prompt_tokens,
            "completion_tokens": est_completion_tokens,
            "total_tokens": est_prompt_tokens + est_completion_tokens,
            "status": status,
            "retries": retries
        })

    def _call_api_with_backoff(self, provider, prompt, temperature, timeout_limit, instruction, max_retries=2):
        key = provider.get("key")
        if not key or "YOUR_" in key or "your_key_here" in key.lower():
            return None, "Missing Key", 0

        key = key.strip()
        url = provider.get("url", "").strip()
        model = provider.get("model", "").strip()
        p_name = provider.get("name", "Unknown")

        if "YOUR_" in url:
            return None, "Placeholder URL", 0

        is_cloudflare = "cloudflare" in p_name.lower()
        is_cohere = "cohere" in p_name.lower()
        is_gemini = "generativelanguage" in url

        base_backoff = 1.0

        for attempt in range(max_retries + 1):
            try:
                if is_gemini:
                    gemini_url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
                    payload = {
                        "system_instruction": {"parts": [{"text": instruction}]},
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {
                            "temperature": temperature,
                            "maxOutputTokens": 8192,
                        }
                    }
                    if "json" in instruction.lower():
                        payload["generationConfig"]["responseMimeType"] = "application/json"

                    response = requests.post(gemini_url, json=payload, timeout=timeout_limit)
                    if response.status_code == 200:
                        data = response.json()
                        raw_text = data['candidates'][0]['content']['parts'][0]['text']
                        clean_text = raw_text.replace("```json", "").replace("```", "").strip()
                        return clean_text, None, attempt

                elif is_cohere:
                    headers = {
                        "Authorization": f"Bearer {key}",
                        "Content-Type": "application/json"
                    }
                    payload = {
                        "model": model,
                        "messages": [
                            {"role": "system", "content": instruction},
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": temperature,
                        "max_tokens": 4000
                    }
                    response = requests.post(url, headers=headers, json=payload, timeout=timeout_limit)
                    if response.status_code == 200:
                        data = response.json()
                        raw_text = data["message"]["content"][0]["text"]
                        clean_text = raw_text.replace("```json", "").replace("```", "").strip()
                        return clean_text, None, attempt

                else:
                    headers = {
                        "Authorization": f"Bearer {key}",
                        "Content-Type": "application/json",
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0.0.0"
                    }
                    if is_cloudflare:
                        acct_id = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
                        if not acct_id or "YOUR_" in acct_id:
                            return None, "Missing Cloudflare Account ID", 0
                        url = f"https://api.cloudflare.com/client/v4/accounts/{acct_id}/ai/v1/chat/completions"

                    payload = {
                        "model": model,
                        "messages": [
                            {"role": "system", "content": instruction},
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": temperature,
                        "max_tokens": 6000
                    }
                    response = requests.post(url, headers=headers, json=payload, timeout=timeout_limit)
                    if response.status_code == 200:
                        data = response.json()
                        raw_text = data['choices'][0]['message']['content']
                        clean_text = raw_text.replace("```json", "").replace("```", "").strip()
                        return clean_text, None, attempt

                if response.status_code in [413, 429, 402, 403]:
                    return None, str(response.status_code), attempt

                if response.status_code in [500, 502, 503, 504] and attempt < max_retries:
                    sleep_time = (base_backoff * (2 ** attempt)) + random.uniform(0.1, 0.5)
                    print(f"⏳ [Backoff] {p_name} transient HTTP {response.status_code}. Retrying in {sleep_time:.2f}s...")
                    time.sleep(sleep_time)
                    continue

                return None, f"Status {response.status_code}: {response.text[:120]}", attempt

            except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as net_err:
                if attempt < max_retries:
                    sleep_time = (base_backoff * (2 ** attempt)) + random.uniform(0.1, 0.5)
                    print(f"⏳ [Backoff] {p_name} network timeout/drop. Retrying in {sleep_time:.2f}s...")
                    time.sleep(sleep_time)
                    continue
                return None, f"Network Timeout: {str(net_err)[:80]}", attempt
            except Exception as e:
                return None, str(e), attempt

        return None, "Max retries exceeded", max_retries

    def _get_role_providers(self, tier="heavy"):
        if tier == "heavy":
            return [
                {"name": "Google (gemini-3.5-flash-lite)", "url": self.urls["google_1"], "key": self.keys["google_1"], "model": "gemini-3.5-flash-lite"},
                {"name": "Groq (gpt-oss-120b)", "url": self.urls["groq"], "key": self.keys["groq"], "model": "openai/gpt-oss-120b"},
                {"name": "Groq (gpt-oss-20b)", "url": self.urls["groq"], "key": self.keys["groq"], "model": "openai/gpt-oss-20b"},
                {"name": "Mistral (ministral-8b-2512)", "url": self.urls["mistral"], "key": self.keys["mistral"], "model": "ministral-8b-2512"},
                {"name": "Mistral (mistral-large-2512)", "url": self.urls["mistral"], "key": self.keys["mistral"], "model": "mistral-large-2512"},
                {"name": "Plugsky (plugsky-lite 20B)", "url": self.urls["plugsky"], "key": self.keys["plugsky"], "model": "plugsky-lite"},
                {"name": "Kilo (kilo-auto/free)", "url": self.urls["kilo"], "key": self.keys["kilo"], "model": "kilo-auto/free"},
                {"name": "LLM7 (DeepSeek-V4-Flash-0731)", "url": self.urls["llm7"], "key": self.keys["llm7"], "model": "DeepSeek-V4-Flash-0731"},
                {"name": "Ollama Cloud (gpt-oss:120b)", "url": self.urls["ollama_cloud"], "key": self.keys["ollama_cloud"], "model": "gpt-oss:120b"},
                {"name": "Agnes (agnes-3.0-flash)", "url": self.urls["agnes"], "key": self.keys["agnes"], "model": "agnes-3.0-flash"},
                {"name": "Z.AI (GLM-4.5-Flash)", "url": self.urls["zai"], "key": self.keys["zai"], "model": "GLM-4.5-Flash"},
                {"name": "Cohere (command-a-reasoning-08-2025)", "url": self.urls["cohere"], "key": self.keys["cohere"], "model": "command-a-reasoning-08-2025"},
                {"name": "Cloudflare (llama-3.1-8b-instruct)", "url": "cloudflare", "key": self.keys["cloudflare"], "model": "@cf/meta/llama-3.1-8b-instruct"},
            ]
        elif tier == "code":
            return [
                {"name": "Groq (openai/gpt-oss-20b)", "url": self.urls["groq"], "key": self.keys["groq"], "model": "openai/gpt-oss-20b"},
                {"name": "Mistral (codestral-2508)", "url": self.urls["mistral"], "key": self.keys["mistral"], "model": "codestral-2508"},
                {"name": "Groq (qwen/qwen3.8-27b)", "url": self.urls["groq"], "key": self.keys["groq"], "model": "qwen/qwen3.8-27b"},
                {"name": "Google (gemini-3.5-flash-lite)", "url": self.urls["google_1"], "key": self.keys["google_1"], "model": "gemini-3.5-flash-lite"},
                {"name": "LLM7 (codestral-latest)", "url": self.urls["llm7"], "key": self.keys["llm7"], "model": "codestral-latest"},
                {"name": "Kilo (poolside/laguna-s-2.1)", "url": self.urls["kilo"], "key": self.keys["kilo"], "model": "poolside/laguna-s-2.1"},
                {"name": "Plugsky (plugsky-lite)", "url": self.urls["plugsky"], "key": self.keys["plugsky"], "model": "plugsky-lite"},
                {"name": "Ollama Cloud (gemma4:31b)", "url": self.urls["ollama_cloud"], "key": self.keys["ollama_cloud"], "model": "gemma4:31b"},
                {"name": "Cohere (north-mini-code-1-0)", "url": self.urls["cohere"], "key": self.keys["cohere"], "model": "north-mini-code-1-0"},
                {"name": "Agnes (agnes-3.0-flash)", "url": self.urls["agnes"], "key": self.keys["agnes"], "model": "agnes-3.0-flash"},
                {"name": "Z.AI (GLM-4.5-Flash)", "url": self.urls["zai"], "key": self.keys["zai"], "model": "GLM-4.5-Flash"},
                {"name": "Cloudflare (llama-3.2-3b-instruct)", "url": "cloudflare", "key": self.keys["cloudflare"], "model": "@cf/meta/llama-3.2-3b-instruct"},
            ]
        else:
            return [
                {"name": "Mistral (ministral-3b-2512 750RPM)", "url": self.urls["mistral"], "key": self.keys["mistral"], "model": "ministral-3b-2512"},
                {"name": "Mistral (ministral-8b-2512 187RPM)", "url": self.urls["mistral"], "key": self.keys["mistral"], "model": "ministral-8b-2512"},
                {"name": "Groq (openai/gpt-oss-20b 1000t/s)", "url": self.urls["groq"], "key": self.keys["groq"], "model": "openai/gpt-oss-20b"},
                {"name": "Google (gemini-3.5-flash-lite 500RPD)", "url": self.urls["google_1"], "key": self.keys["google_1"], "model": "gemini-3.5-flash-lite"},
                {"name": "Google (gemini-3.1-flash-lite 500RPD)", "url": self.urls["google_1"], "key": self.keys["google_1"], "model": "gemini-3.1-flash-lite"},
                {"name": "Plugsky (plugsky-micro)", "url": self.urls["plugsky"], "key": self.keys["plugsky"], "model": "plugsky-micro"},
                {"name": "Cloudflare (llama-3.2-3b-instruct)", "url": "cloudflare", "key": self.keys["cloudflare"], "model": "@cf/meta/llama-3.2-3b-instruct"},
                {"name": "Kilo (google/gemma-4-26b-a4b-it)", "url": self.urls["kilo"], "key": self.keys["kilo"], "model": "google/gemma-4-26b-a4b-it"},
                {"name": "LLM7 (gpt-oss:20b)", "url": self.urls["llm7"], "key": self.keys["llm7"], "model": "gpt-oss:20b"},
                {"name": "Z.AI (GLM-4.7-Flash)", "url": self.urls["zai"], "key": self.keys["zai"], "model": "GLM-4.7-Flash"},
                {"name": "Cohere (command-r7b-12-2024)", "url": self.urls["cohere"], "key": self.keys["cohere"], "model": "command-r7b-12-2024"},
            ]

    def think(self, prompt, agent_role="general", temperature=0.0):
        start_t = time.time()

        if agent_role == "reader":
            sys_instruct = (
                "CRITICAL: You are a Universal Relational Mapper. Output ONLY pure JSON. "
                "Extract the exact logic circuit from the provided PDF policy including thresholds and verbatim HTML templates."
            )
            dynamic_timeout = 60
            providers = self._get_role_providers("heavy")

        elif agent_role == "scout":
            sys_instruct = "CRITICAL: You are a Schema Scout. Output ONLY pure JSON focusing on required columns."
            dynamic_timeout = 30
            providers = self._get_role_providers("fast")

        elif agent_role == "coder":
            sys_instruct = (
                "CRITICAL: You are an autonomous Data Maintainer API. "
                "Output ONLY pure valid JSON. DO NOT wrap in ```json or markdown."
            )
            dynamic_timeout = 45
            providers = self._get_role_providers("code")

        elif agent_role == "auditor":
            sys_instruct = (
                "CRITICAL: You are the Compliance Auditor API. Output ONLY pure, valid, compact JSON. "
                "1. Inside 'excel_updates', include 'pass_condition' (e.g., '85.54 >= 75.0'), 'status_if_pass', and 'status_if_fail'.\n"
                "2. DO NOT include 'llm_native_alert' inside 'excel_updates' (to keep JSON compact so all 40 rows fit!).\n"
                "3. Put formatted HTML Telegram alerts ONLY inside the root 'alerts' array, and ONLY for violating/detained entities."
            )
            dynamic_timeout = 60
            providers = self._get_role_providers("heavy")

        elif agent_role == "gatekeeper":
            sys_instruct = "CRITICAL: You are an Ingestion Gatekeeper. Output pure JSON."
            dynamic_timeout = 25
            providers = self._get_role_providers("fast")

        elif agent_role == "evaluator":
            sys_instruct = (
                "CRITICAL: You are a strict Policy Adjudicator. Output ONLY pure JSON. "
                "Evaluate against the policy logic gates in order. First matching condition wins."
            )
            dynamic_timeout = 45
            providers = self._get_role_providers("heavy")

        elif agent_role == "executor":
            sys_instruct = (
                "CRITICAL: You are a strict Transaction Executor. Output ONLY pure JSON. "
                "Wrap Flow 3 patches inside 'excel_micro_patches'."
            )
            dynamic_timeout = 40
            providers = self._get_role_providers("code")

        elif agent_role == "fixer":
            sys_instruct = "CRITICAL: You are a JSON repair API. Fix syntax, target ID, or schema errors and output pure JSON."
            dynamic_timeout = 40
            providers = self._get_role_providers("code")

        elif agent_role == "assistant":
            sys_instruct = (
                "You are a Universal Support Assistant. Answer based ONLY on the provided dataset in warm, full sentences. Do NOT use JSON."
            )
            dynamic_timeout = 30
            providers = self._get_role_providers("fast")

        else:
            sys_instruct = "CRITICAL: You are a Concierge Routing API. Output ONLY pure JSON."
            dynamic_timeout = 25
            providers = self._get_role_providers("fast")

        for provider in providers:
            key = provider.get("key")
            if not key or "YOUR_" in key or "your_key_here" in key.lower():
                continue

            call_start = time.time()
            answer, error, retries_used = self._call_api_with_backoff(
                provider, prompt, temperature, dynamic_timeout, sys_instruct, max_retries=2
            )
            call_latency = time.time() - call_start

            if answer:
                self._record_telemetry(agent_role, provider["name"], call_latency, prompt, answer, "SUCCESS", retries_used)
                return answer, provider["name"]

            self._record_telemetry(agent_role, provider["name"], call_latency, prompt, None, f"FAIL:{error}", retries_used)

            if error in ["413", "429", "402", "403"]:
                print(f"[Swarm Router] {provider['name']} Quota/Size Limit ({error}). Instantly hopping to next free node...")
                continue

            print(f"[Swarm Router] {provider['name']} Failed ({error}). Hopping to next free node...")

        total_elapsed = time.time() - start_t
        print(f"[Swarm Router] ALL CONFIGURED FREE NODES EXHAUSTED after {total_elapsed:.2f}s.")
        return None, "Offline"
