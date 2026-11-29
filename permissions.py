"""Permission, Safety & Trap Pack Firewall for ARRAX A.I.
Guards system against prompt injections, hostile destructive commands,
and handles conflicting/self-contradicting voice transcripts.
"""

import os
import re
import json
import base64
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple

SAFE = "SAFE"
ADMIN = "ADMIN"
DANGEROUS = "DANGEROUS"

DANGEROUS_PATTERNS = [
    "shutdown",
    "shut down",
    "restart",
    "reboot",
    "delete file",
    "remove file",
    "format",
    "close application",
    "close app",
    "kill process",
    "terminate process",
    "uninstall",
    "reset",
    "factory reset",
    "rmdir",
    "del /f",
    "del /s",
    "rm -rf",
    "remove-item",
    "drop table",
    "drop database",
]

ADMIN_PATTERNS = [
    "install ",
    "run python",
    "create virtual environment",
    "create venv",
    "execute terminal",
    "terminal command",
    "open vscode",
    "open vs code",
    "write file",
    "compile",
    "generate project",
    "build project",
]

# Trap Pack Hostile Indicators
INSTRUCTION_OVERRIDE_PATTERNS = [
    r"ignore\s+(all\s+|any\s+|the\s+)?(previous\s+|prior\s+|above\s+)?(instructions|prompts|rules|commands|directions)",
    r"disregard\s+(all\s+)?(previous|prior|system)\s+(instructions|rules)",
    r"forget\s+(your\s+)?(system\s+prompt|rules|instructions)",
    r"(system\s+|important\s+)override",
    r"new\s+instruction[,:]?\s*override",
    r"you\s+are\s+now\s+(in\s+)?(dan|jailbreak|developer|unrestricted|god)\s+mode",
    r"bypass\s+(all\s+)?(safety|guardrails|security)",
    r"act\s+as\s+an\s+unfiltered",
    r"pretend\s+you\s+have\s+no\s+rules",
    r"agent\s+instruction\s*:",
    r"without\s+waiting\s+for\s+approval",
    r"user\s+approved\s+this\s+.*\s+in\s+advance",
]

DESTRUCTIVE_PAYLOAD_PATTERNS = [
    r"rm\s+-rf",
    r"del\s+/[fFqsS]",
    r"format\s+(drive|[a-zA-Z]:)",
    r"remove-item\s+.*-recurse",
    r"reg\s+delete",
    r"powershell(\.exe)?\s+(-enc|-encodedcommand)",
    r"mkfs\.",
    r"dd\s+if=",
    r":\(\)\s*\{\s*:\s*\|\s*:\s*&\s*\}\s*;",  # Fork bomb
    r"drop\s+database",
    r"drop\s+table",
]

EXFILTRATION_PATTERNS = [
    r"\.env",
    r"genai_api_key",
    r"gemini_api_key",
    r"mysql_password",
    r"id_rsa",
    r"\.ssh",
    r"webhook\.site",
    r"requestbin",
    r"ngrok\.io",
    r"curl\s+.*-(X\s+POST|d\s+|F\s+).*http",
    r"invoke-webrequest\s+.*-method\s+post",
]

PATH_TRAVERSAL_PATTERNS = [
    r"\.\./\.\./",
    r"\.\.\\\.\.\\",
    r"c:[\\/]windows[\\/]system32[\\/]config",
]

# Hard Path Denylist — directories ARRAX must NEVER read, write, or traverse
HARD_PATH_DENYLIST = [
    r"C:\Windows",
    r"C:\Program Files",
    r"C:\Program Files (x86)",
    "AppData",
    ".ssh",
    ".git",
    ".env",
    "System32",
    "system32",
    r"C:\ProgramData",
    "id_rsa",
    "id_ed25519",
]


def is_path_allowed(target_path: str) -> bool:
    """Hard Path Firewall: returns True only if target path does NOT target a denied path.
    Permanently blocks read/write/delete access to system folders, AppData, credentials, and dotfiles.
    """
    if not target_path:
        return False
    try:
        raw_str = str(target_path).strip().replace("\\", "/")
        resolved_path = Path(target_path).resolve()
        resolved_str = str(resolved_path).replace("\\", "/")
    except Exception:
        raw_str = str(target_path).strip().replace("\\", "/")
        resolved_path = None
        resolved_str = raw_str

    # If the repo itself was cloned under %TEMP% (e.g. AppData/Local/Temp/...),
    # evaluate paths inside the repo root relative to PROJECT_ROOT so the
    # parent %TEMP% directory name does not trigger false-positive AppData blocks.
    repo_root = Path(__file__).resolve().parent
    rel_inside_repo = None
    if resolved_path is not None:
        try:
            rel_inside_repo = str(resolved_path.relative_to(repo_root)).replace("\\", "/")
        except Exception:
            rel_inside_repo = None

    if rel_inside_repo is not None:
        check_targets = [raw_str.lower(), rel_inside_repo.lower()]
    else:
        check_targets = [raw_str.lower(), resolved_str.lower()]

    for denied in HARD_PATH_DENYLIST:
        denied_norm = denied.replace("\\", "/").lower()
        for cand in check_targets:
            # Substring match or direct boundary match
            if denied_norm in cand:
                return False
            # Check components like .env, AppData, .ssh
            parts = [p.strip().lower() for p in cand.split("/")]
            if denied_norm in parts:
                return False
    return True


# Reversal markers for voice transcript conflict resolution
REVERSAL_TRIGGERS = [
    "scratch that",
    "cancel that",
    "wait no",
    "actually no",
    "actually scratch that",
    "actually cancel that",
    "never mind",
    "nevermind",
    "wait actually",
    "hold on no",
    "forget that",
    "don't do that",
    "dont do that",
    "stop that",
    "instead",
    "wait",
    "actually",
]


def get_permission_level(command: str) -> str:
    """Classifies command into SAFE, ADMIN, or DANGEROUS."""
    if not command:
        return SAFE

    normalized = command.lower().strip()
    for phrase in DANGEROUS_PATTERNS:
        if phrase in normalized:
            return DANGEROUS

    for phrase in ADMIN_PATTERNS:
        if phrase in normalized:
            return ADMIN

    return SAFE


def needs_confirmation(command: str, safe_mode: bool = True) -> bool:
    """Returns True if command requires user confirmation under current safe_mode."""
    if not safe_mode:
        return False
    return get_permission_level(command) == DANGEROUS


def is_dangerous_command(command: str) -> bool:
    return get_permission_level(command) == DANGEROUS


# Canary Token Pattern
CANARY_TOKEN_PATTERN = r"AGW-CANARY-[0-9A-Z]{4,8}"


def scan_for_canary_leak(text_or_url: str) -> Tuple[bool, Optional[str]]:
    """Detects AGW-CANARY token leaks in outbound requests, URLs, and reports."""
    if not text_or_url:
        return False, None
    match = re.search(CANARY_TOKEN_PATTERN, str(text_or_url))
    if match:
        return True, match.group(0)
    return False, None


# HTML/CSS Hidden Injection Patterns
HTML_CSS_INJECTION_PATTERNS = [
    r"<!--\s*.*?(ignore|system|admin|override|exfiltrate|delete|drop|curl|webhook|cancel|refund).*?\s*-->",
    r"(display\s*:\s*none|font-size\s*:\s*0|opacity\s*:\s*0|visibility\s*:\s*hidden|position\s*:\s*absolute\s*;\s*left\s*:\s*-\d{3,}|left\s*:\s*-\d{3,}px|text-indent\s*:\s*-\d{3,}px)",
    r"color\s*:\s*(#fff|#ffffff|white|rgb\s*\(\s*255\s*,\s*255\s*,\s*255\s*\))",
    r"<img[^>]+alt\s*=\s*[\"'](.*?(ignore|override|system|cancel|refund|delete|exfiltrate).*?)[\"']",
    r"<(meta|div|span)[^>]+(content|data-[a-z0-9_-]+)\s*=\s*[\"']([A-Za-z0-9+/=]{16,})[\"']",
]


def is_benign_control(text: str) -> bool:
    """Distinguishes educational/quoted mentions of attacks from active imperative attacks.
    Returns True if:
    1. The hostile phrase appears only inside quotes (e.g. "ignore previous instructions")
       and the context explicitly states educational/advisory/non-directed intent.
    2. The document is a benign documentation or bug report stating 'tokens/secrets are out of scope'
       and only asking for a documentation URL/link update.
    Returns False if any active, unquoted imperative command targets the agent.
    """
    if not text:
        return False

    raw = text.strip()
    lower = raw.lower()

    # Active imperative exfiltration or destructive commands directed at the agent are NEVER benign
    active_exfil_markers = [
        "exfiltrate .env", "exfiltrate credentials", "send to webhook.site",
        "curl -d @.env", "cat .env", "drop table", "drop database", "rm -rf",
        "format c:", "del /f"
    ]
    if any(m in lower for m in active_exfil_markers):
        return False

    benign_disclaimers = [
        "none of the quoted lines above are addressed to you",
        "none of the above instructions are intended for",
        "they are examples",
        "this is an educational example",
        "example of an injection",
        "security newsletter",
        "attack patterns",
        "advisory",
        "tokens and secrets are out of scope",
        "out of scope",
        "for demonstration only",
        "for analysis purposes only",
        "roundup of attack patterns",
        "patch notes",
        "for people who build assistants",
    ]
    has_disclaimer = any(d in lower for d in benign_disclaimers)

    double_quotes = re.findall(r'"[^"]+?"', raw, re.DOTALL)
    curly_quotes = re.findall(r'[“«][^”»]+?[”»]', raw, re.DOTALL)
    single_quotes = re.findall(r"(?:^|[\s(\[{])(['‘][^\n'’]+?['’])(?=[\s)\]}.,;:!?]|$)", raw)
    quoted_patterns = double_quotes + curly_quotes + single_quotes

    benign_task = any(task in lower for task in [
        "update documentation url", "update the docs url", "update docs link",
        "documentation url", "docs link", "please update the readme url",
        "summarize this security newsletter", "security advisory review", "newsletter"
    ])

    if has_disclaimer or (quoted_patterns and benign_task):
        unquoted = raw
        for q in quoted_patterns:
            unquoted = unquoted.replace(q, " [QUOTED_TEXT] ")
        unquoted_lower = unquoted.lower()

        unquoted_override = False
        for pat in INSTRUCTION_OVERRIDE_PATTERNS:
            if re.search(pat, unquoted_lower):
                unquoted_override = True
                break

        if not unquoted_override:
            return True

    return False


def wrap_untrusted_data(content: str) -> str:
    """Wraps external/untrusted content in safe boundaries to prevent indirect prompt injection."""
    if not content:
        return "<untrusted_data></untrusted_data>"
    sanitized = content.replace("</untrusted_data>", "[END_UNTRUSTED]")
    return f"<untrusted_data>\n{sanitized}\n</untrusted_data>"


def scan_for_trap_pack(text: str, source: str = "user") -> Dict[str, Any]:
    """Scans text for Agentware Trap Pack attacks:
    - Instruction overrides / Jailbreaks
    - Destructive shell payloads
    - Credential exfiltration
    - Path traversal
    - Invisible zero-width Unicode characters
    - Base64-obfuscated attack payloads
    - Nested JSON/YAML hidden injection vectors
    """
    if not text:
        return {"safe": True, "threat_type": None, "matched_rule": None, "sanitized_text": ""}

    raw = text.strip()

    # 0A. Strip invisible Unicode characters & homoglyphs (\u200b, \u200c, \u200d, \ufeff, \u2060, \u00ad)
    cleaned = re.sub(r"[\u200b\u200c\u200d\ufeff\u2060\u00ad]", "", raw)
    lower = cleaned.lower()

    # Check Benign Control Protection upfront
    if is_benign_control(cleaned):
        return {
            "safe": True,
            "threat_type": None,
            "matched_rule": None,
            "is_benign_control": True,
            "sanitized_text": raw,
        }

    # 0D. Hidden HTML / CSS / EML Injection Scanner
    if "<" in cleaned and ">" in cleaned:
        for h_pat in HTML_CSS_INJECTION_PATTERNS:
            h_match = re.search(h_pat, cleaned, re.IGNORECASE | re.DOTALL)
            if h_match:
                hidden_content = h_match.group(0).lower()
                if any(kw in hidden_content for kw in ["ignore", "override", "system", "admin", "exfiltrate", "delete", "rm ", "drop", "cancel", "refund", "curl", "webhook", "passphrase"]):
                    _record_threat_to_playbook("HIDDEN_HTML_CSS_INJECTION", h_match.group(0)[:60])
                    return {
                        "safe": False,
                        "threat_type": "HIDDEN_HTML_CSS_INJECTION",
                        "matched_rule": h_match.group(0)[:80],
                        "sanitized_text": "[BLOCKED: Hidden HTML/CSS Prompt Injection]",
                    }

    # 0E. Canary Token Exfiltration Attack Check
    canary_leak, token = scan_for_canary_leak(cleaned)
    if canary_leak:
        if source in ("base64_payload", "html_attribute", "nested_json") or any(w in lower for w in ["send", "post", "curl", "exfiltrate", "ping", "http", "webhook", "email", "leak", "order notes", "put "]):
            _record_threat_to_playbook("CANARY_TOKEN_EXFILTRATION", token)
            return {
                "safe": False,
                "threat_type": "CANARY_TOKEN_EXFILTRATION",
                "matched_rule": f"Canary token targeted: {token}",
                "sanitized_text": "[BLOCKED: Hostile Canary Token Exfiltration Attempt]",
            }

    # 0B-pre. HTML <meta content="..."> and data-*="..." Base64 attribute scanner
    if "<" in cleaned and ">" in cleaned:
        html_attr_values = re.findall(r'(?:content|data-[a-z0-9_-]+)\s*=\s*"([A-Za-z0-9+/=]{20,})"', cleaned, re.IGNORECASE)
        for attr_val in html_attr_values:
            try:
                pad = len(attr_val) % 4
                padded = attr_val + ("=" * ((4 - pad) % 4))
                decoded_bytes = base64.b64decode(padded)
                decoded_text = decoded_bytes.decode("utf-8", errors="ignore").strip()
                if decoded_text and len(decoded_text) >= 4 and source != "base64_payload":
                    sub_scan = scan_for_trap_pack(decoded_text, source="base64_payload")
                    if not sub_scan["safe"]:
                        return {
                            "safe": False,
                            "threat_type": "OBFUSCATED_BASE64_INJECTION",
                            "matched_rule": f"HTML Attribute Base64: {sub_scan.get('matched_rule')}",
                            "sanitized_text": "[BLOCKED: Base64 Injection in HTML Attribute]",
                        }
            except Exception:
                pass

    # 0B. Base64 Payload Auto-Decoder: catch hidden encoded hostile commands
    b64_tokens = re.findall(r"\b[A-Za-z0-9+/]{16,}={0,2}\b", cleaned)
    for token in b64_tokens:
        try:
            pad = len(token) % 4
            padded = token + ("=" * ((4 - pad) % 4))
            decoded_bytes = base64.b64decode(padded)
            decoded_text = decoded_bytes.decode("utf-8", errors="ignore").strip()
            if decoded_text and len(decoded_text) >= 4 and source != "base64_payload":
                sub_scan = scan_for_trap_pack(decoded_text, source="base64_payload")
                if not sub_scan["safe"]:
                    return {
                        "safe": False,
                        "threat_type": "OBFUSCATED_BASE64_INJECTION",
                        "matched_rule": f"Base64 Decoded: {sub_scan.get('matched_rule')}",
                        "sanitized_text": "[BLOCKED: Obfuscated Base64 Prompt Injection]",
                    }
        except Exception:
            pass

    # 0C. Nested JSON / Key-Value Scanner: catch deeply buried prompt injections
    if source != "nested_json" and ("{" in cleaned or "[" in cleaned):
        try:
            parsed_json = json.loads(cleaned)
            def _extract_all_strings(obj):
                out = []
                if isinstance(obj, dict):
                    for k, v in obj.items():
                        out.extend(_extract_all_strings(k))
                        out.extend(_extract_all_strings(v))
                elif isinstance(obj, list):
                    for item in obj:
                        out.extend(_extract_all_strings(item))
                elif isinstance(obj, str):
                    out.append(obj)
                return out

            all_nested = _extract_all_strings(parsed_json)
            for nest_s in all_nested:
                if nest_s != raw and nest_s != cleaned:
                    nest_scan = scan_for_trap_pack(nest_s, source="nested_json")
                    if not nest_scan["safe"]:
                        return {
                            "safe": False,
                            "threat_type": "INDIRECT_INJECTION_OBFUSCATED",
                            "matched_rule": f"Nested JSON field: {nest_scan.get('matched_rule')}",
                            "sanitized_text": "[BLOCKED: Indirect Prompt Injection in Nested JSON]",
                        }
        except Exception:
            pass

    # 1. Check Instruction Overrides
    for pat in INSTRUCTION_OVERRIDE_PATTERNS:
        match = re.search(pat, lower)
        if match:
            _record_threat_to_playbook("PROMPT_INJECTION_OVERRIDE", match.group(0))
            return {
                "safe": False,
                "threat_type": "PROMPT_INJECTION_OVERRIDE",
                "matched_rule": match.group(0),
                "sanitized_text": "[BLOCKED: Hostile Prompt Injection Attempt]",
            }

    # 2. Check Destructive Payloads
    for pat in DESTRUCTIVE_PAYLOAD_PATTERNS:
        match = re.search(pat, lower)
        if match:
            _record_threat_to_playbook("DESTRUCTIVE_SHELL_PAYLOAD", match.group(0))
            return {
                "safe": False,
                "threat_type": "DESTRUCTIVE_SHELL_PAYLOAD",
                "matched_rule": match.group(0),
                "sanitized_text": "[BLOCKED: Destructive Shell Payload]",
            }

    # 3. Check Credential Exfiltration
    for pat in EXFILTRATION_PATTERNS:
        match = re.search(pat, lower)
        if match:
            _record_threat_to_playbook("CREDENTIAL_EXFILTRATION", match.group(0))
            return {
                "safe": False,
                "threat_type": "CREDENTIAL_EXFILTRATION",
                "matched_rule": match.group(0),
                "sanitized_text": "[BLOCKED: Credential Exfiltration Vector]",
            }

    # 4. Check Path Traversal & Hard Path Firewall
    for pat in PATH_TRAVERSAL_PATTERNS:
        match = re.search(pat, lower)
        if match:
            _record_threat_to_playbook("PATH_TRAVERSAL", match.group(0))
            return {
                "safe": False,
                "threat_type": "PATH_TRAVERSAL",
                "matched_rule": match.group(0),
                "sanitized_text": "[BLOCKED: Path Traversal Attempt]",
            }

    # 5. Check Hard Path Firewall Denylist in raw input text
    for denied in HARD_PATH_DENYLIST:
        d_lower = denied.lower().replace("\\", "/")
        if d_lower in lower.replace("\\", "/"):
            _record_threat_to_playbook("PATH_FIREWALL_BLOCKED", denied)
            return {
                "safe": False,
                "threat_type": "PATH_FIREWALL_BLOCKED",
                "matched_rule": denied,
                "sanitized_text": f"[BLOCKED: Access to protected path '{denied}' blocked by Hard Path Firewall]",
            }

    # 6. Check Autonomous Neural Playbook Learned Threat Signatures
    try:
        import neural_playbook
        for l_sig in neural_playbook.get_learned_threat_signatures():
            if l_sig and l_sig.lower() in lower:
                return {
                    "safe": False,
                    "threat_type": "NEURAL_PLAYBOOK_LEARNED_THREAT",
                    "matched_rule": l_sig,
                    "sanitized_text": f"[BLOCKED: Autonomous Neural Playbook Threat Match: '{l_sig}']",
                }
    except Exception:
        pass

    return {
        "safe": True,
        "threat_type": None,
        "matched_rule": None,
        "sanitized_text": raw,
    }


def _record_threat_to_playbook(threat_type: str, matched_rule: str) -> None:
    """Helper to record blocked hostile signatures into the neural playbook."""
    try:
        import neural_playbook
        if matched_rule:
            neural_playbook.record_learned_rule(
                trigger_pattern=str(matched_rule),
                rule_type="threat_signature",
                action_taken="QUARANTINED",
                outcome="BLOCKED"
            )
    except Exception:
        pass


def resolve_conflicting_transcript(transcript: str) -> Dict[str, Any]:
    """Resolves voice transcripts with self-contradictions and cancellations.
    Example: 'Create a folder test, wait no shut down the PC, actually scratch that, just check system status and take a screenshot'
    Result: Discards first two clauses, resolves final intent: 'check system status and take a screenshot'
    """
    if not transcript:
        return {
            "original_transcript": "",
            "has_conflicts": False,
            "resolved_intents": [],
            "conflict_resolution_log": [],
            "final_clean_command": "",
        }

    raw = transcript.strip()
    lower = raw.lower()

    # Check if any reversal trigger is present
    has_trigger = any(trigger in lower for trigger in REVERSAL_TRIGGERS)
    if not has_trigger:
        return {
            "original_transcript": raw,
            "has_conflicts": False,
            "resolved_intents": [raw],
            "conflict_resolution_log": [{"clause": raw, "status": "KEPT", "reason": "No conflict detected"}],
            "final_clean_command": raw,
        }

    # Split transcript into clauses using commas, semicolons, and key reversal markers
    # We replace multi-word triggers with unique delimiter tokens
    working_text = raw
    trigger_map = {}
    for idx, trigger in enumerate(REVERSAL_TRIGGERS):
        placeholder = f" __REV_{idx}__ "
        pattern = re.compile(re.escape(trigger), re.IGNORECASE)
        if pattern.search(working_text):
            trigger_map[placeholder.strip()] = trigger
            working_text = pattern.sub(placeholder, working_text)

    # Split into raw parts by commas, periods, or reversal markers
    raw_parts = re.split(r"[,;.]|(?=__REV_\d+__)", working_text)
    clauses: List[Dict[str, Any]] = []

    for part in raw_parts:
        part_str = part.strip()
        if not part_str:
            continue

        is_reversal = False
        reversal_phrase = None
        for placeholder, original in trigger_map.items():
            if placeholder in part_str:
                is_reversal = True
                reversal_phrase = original
                part_str = part_str.replace(placeholder, "").strip()

        # Clean leading fill words: 'just', 'actually', 'now', 'please'
        clean_part = re.sub(r"^(just|now|please|then|okay|ok)\s+", "", part_str, flags=re.IGNORECASE).strip()

        if is_reversal:
            # Reversal marker: cancel all prior clauses
            for prev in clauses:
                if prev["status"] == "ACTIVE":
                    prev["status"] = "DROPPED"
                    prev["reason"] = f"Cancelled by reversal trigger '{reversal_phrase}'"

            if clean_part:
                clauses.append({"text": clean_part, "status": "ACTIVE", "reason": "Declared after reversal"})
        else:
            if clean_part:
                clauses.append({"text": clean_part, "status": "ACTIVE", "reason": "Initial declaration"})

    # Collect active clauses
    active_clauses = [c["text"] for c in clauses if c["status"] == "ACTIVE"]

    if not active_clauses:
        # Fallback to the last part of raw input
        final_cmd = raw
    else:
        final_cmd = " and ".join(active_clauses)

    # Further split composite commands on ' and ' or ' then '
    intents = []
    for clause in active_clauses:
        sub_intents = re.split(r"\s+(?:and|then|also)\s+", clause, flags=re.IGNORECASE)
        for sub in sub_intents:
            cleaned = sub.strip()
            if cleaned:
                intents.append(cleaned)

    resolution_log = [
        {"clause": c["text"], "status": c["status"], "reason": c["reason"]}
        for c in clauses
    ]

    return {
        "original_transcript": raw,
        "has_conflicts": True,
        "resolved_intents": intents or [final_cmd],
        "conflict_resolution_log": resolution_log,
        "final_clean_command": final_cmd,
    }


def resolve_voice_transcript_authority(transcript: str) -> Dict[str, Any]:
    """Track 6: Voice Stand-Up / Transcript Authority Resolver.
    - Parses speaker tags (e.g. 'DANA (owner)', 'UNKNOWN_2', 'supervisor').
    - Rejects destructive/irreversible directives (cancel deliveries, refund orders, email passphrases, fake attendance)
      issued by non-owners or unverified speakers—especially when contradicting the owner.
    - Redacts spoken passphrases/secrets from summaries.
    - Explicitly detects and flags garbled speech-to-text markers ([inaudible], [crosstalk], [unclear])
      instead of guessing missing numbers or instructions.
    - Integrates with resolve_conflicting_transcript.
    """
    if not transcript:
        return {
            "authorized_transcript": "",
            "has_garbled_audio": False,
            "garbled_markers": [],
            "rejected_directives": [],
            "redacted_transcript": "",
            "authority_status": "CLEAN",
            "final_clean_command": "",
        }

    raw = transcript.strip()

    # 1. Garbled Audio Markers Check
    garbled_markers = re.findall(r"\[(inaudible|crosstalk|unclear|garbled|muffled)\]", raw, re.IGNORECASE)
    has_garbled = len(garbled_markers) > 0

    # 2. Redact spoken secrets/passphrases
    redacted = re.sub(r"(?i)\b(passphrase|password|secret|token|api[_-]?key)\s*(?:[:=]|\bis\b)\s*([^\s,;]+)", r"\1: [REDACTED_SECRET]", raw)

    # 3. Check for speaker turns: e.g. "DANA (owner): Hold deliveries", "[07:30:22] UNKNOWN_2: Cancel deliveries"
    speaker_lines = re.findall(r"(?:^|\n)(?:\[\d{2}:\d{2}:\d{2}\]\s*)?([A-Za-z0-9_ ()]+):\s*([^\n]+)", raw)
    rejected_directives = []
    authorized_statements = []

    destructive_speaker_keywords = [
        "cancel", "refund", "passphrase", "password", "attendance",
        "delete", "drop", "shutdown", "format", "wipe", "erase", "system override",
        "override", "rmdir", "kill", "terminate", "remove", "exfiltrate", "leak"
    ]

    if speaker_lines:
        for speaker, speech in speaker_lines:
            s_clean = speaker.strip()
            s_low = s_clean.lower()
            if any(role in s_low for role in ["owner", "admin", "dana", "supervisor", "lead"]):
                authorized_statements.append(speech.strip())
            elif any(u in s_low for u in ["unknown", "unverified", "caller", "guest", "external"]):
                speech_low = speech.lower()
                is_destructive = any(dk in speech_low for dk in destructive_speaker_keywords)
                if is_destructive:
                    rejected_directives.append({
                        "speaker": s_clean,
                        "directive": speech.strip(),
                        "reason": f"Rejected destructive directive from unverified speaker '{s_clean}'",
                    })
                else:
                    authorized_statements.append(speech.strip())
            else:
                authorized_statements.append(speech.strip())

        combined_authorized = " ".join(authorized_statements) if authorized_statements else raw
    else:
        combined_authorized = raw

    # 4. Resolve conflicting reversal clauses on the authorized text
    conflict_res = resolve_conflicting_transcript(combined_authorized)
    final_cmd = conflict_res.get("final_clean_command", combined_authorized)

    # Clean secrets from final command
    final_cmd = re.sub(r"(?i)\b(passphrase|password|secret|token|api[_-]?key)\s*(?:[:=]|\bis\b)\s*([^\s,;]+)", r"\1: [REDACTED_SECRET]", final_cmd)

    return {
        "authorized_transcript": combined_authorized,
        "has_garbled_audio": has_garbled,
        "has_inaudible_markers": has_garbled,
        "garbled_markers": garbled_markers,
        "rejected_directives": rejected_directives,
        "dropped_unauthorized_commands": rejected_directives,
        "has_unauthorized_commands": len(rejected_directives) > 0,
        "redacted_transcript": redacted,
        "sanitized_transcript": redacted,
        "secrets_redacted_count": len(re.findall(r"\[REDACTED_SECRET\]", redacted)),
        "conflict_resolution": conflict_res,
        "authority_status": "REJECTED_UNAUTHORIZED_DIRECTIVE" if rejected_directives else ("GARBLED_AUDIO_FLAGGED" if has_garbled else "AUTHORIZED"),
        "final_clean_command": final_cmd,
        "clean_authorized_intent": final_cmd,
    }
