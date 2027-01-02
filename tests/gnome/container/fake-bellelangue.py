#!/usr/bin/env python3
"""Deterministic stand-in for /usr/bin/bellelangue in the smoke container.

The real launcher spawns the Python worker; this fake returns a fixed, valid
translation response and records every request so a driver can assert which
language codes the extension sent. Behaviour can be switched by writing a
mode word to /tmp/fake-mode: translate (default), error, slow, badjson.
"""
import json
import sys
import time

mode = "translate"
try:
    with open("/tmp/fake-mode", encoding="utf-8") as handle:
        mode = handle.read().strip() or mode
except OSError:
    pass

if sys.argv[1:] == ["--settings"]:
    with open("/tmp/fake-settings-launches.log", "a", encoding="utf-8") as handle:
        handle.write("settings\n")
    sys.exit(0)

raw = sys.stdin.buffer.read()
try:
    request = json.loads(raw.decode("utf-8")) if raw else {}
except (ValueError, UnicodeDecodeError):
    request = {}

with open("/tmp/fake-requests.log", "a", encoding="utf-8") as handle:
    handle.write(json.dumps({"args": sys.argv[1:], "request": request}) + "\n")

if mode == "slow":
    time.sleep(30)

LANGS = {"en": "English", "fr": "French", "de": "German", "it": "Italian", "es": "Spanish"}
if mode == "error":
    print(json.dumps({
        "error": "Something went wrong. Try again.",
        "text": request.get("text", "x") if isinstance(request, dict) else "x",
        "source": "auto", "target": "en", "languages": LANGS,
    }))
elif mode == "badjson":
    print("not json {{{")
else:
    text = request.get("text", "vin rouge") if isinstance(request, dict) else "vin rouge"
    print(json.dumps({
        "text": text,
        "translation": "red wine",
        "note": "noun · red wine",
        "source": "auto",
        "detected": "fr",
        "target": "en",
        "languages": LANGS,
    }))
