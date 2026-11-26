"""
services/auth.py
=================
Minimal local password-protection store used by the Settings > Password
Settings section and the startup unlock prompt.

Note: this uses a salted SHA-256 hash in a local JSON file, which is
adequate for a local desktop-cleaning-tool "keep other household users
out" style lock — it is NOT intended as cryptographic-grade account
security. Swapping in Windows DPAPI / Credential Manager would be the
production-grade upgrade path.
"""

from __future__ import annotations
import os
import json
import hashlib

import app_config

AUTH_PATH = os.path.join(app_config.APP_DATA_ROOT, "auth.json")
_SALT = "wsca-v1-" + app_config.APPLICATION_GUID


def _hash(password: str) -> str:
    return hashlib.sha256((_SALT + password).encode("utf-8")).hexdigest()


def _load() -> dict:
    if not os.path.exists(AUTH_PATH):
        # First run on this machine: seed with the default password so the
        # app is protected out of the box (see app_config.DEFAULT_PASSWORD).
        data = {"protection_enabled": True, "password_hash": _hash(app_config.DEFAULT_PASSWORD)}
        _save(data)
        return data
    try:
        with open(AUTH_PATH, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {"protection_enabled": True, "password_hash": _hash(app_config.DEFAULT_PASSWORD)}


def _save(data: dict):
    os.makedirs(app_config.APP_DATA_ROOT, exist_ok=True)
    with open(AUTH_PATH, "w", encoding="utf-8") as fh:
        json.dump(data, fh)


def has_password() -> bool:
    return bool(_load().get("password_hash"))


def is_protection_enabled() -> bool:
    return bool(_load().get("protection_enabled", True))


def set_protection_enabled(enabled: bool):
    data = _load()
    data["protection_enabled"] = enabled
    _save(data)


def verify_password(password: str) -> bool:
    data = _load()
    stored = data.get("password_hash")
    if not stored:
        return True  # no password configured yet — nothing to check against
    return stored == _hash(password)


def set_password(new_password: str):
    data = _load()
    data["password_hash"] = _hash(new_password)
    _save(data)


def clear_password():
    data = _load()
    data["password_hash"] = None
    _save(data)


def password_strength(password: str) -> tuple[str, float, str]:
    """Returns (label, ratio 0-1, color) for a live strength meter."""
    if not password:
        return "", 0.0, "#4d6373"
    length = len(password)
    variety = sum([
        any(c.islower() for c in password),
        any(c.isupper() for c in password),
        any(c.isdigit() for c in password),
        any(not c.isalnum() for c in password),
    ])
    score = 0
    if length >= 6:
        score += 1
    if length >= 10:
        score += 1
    if length >= 14:
        score += 1
    score += variety
    score = min(score, 6)
    ratio = score / 6.0
    if score <= 2:
        return "Weak", ratio, "#ef4444"
    if score <= 4:
        return "Medium", ratio, "#f59e0b"
    return "Strong", ratio, "#22c55e"
