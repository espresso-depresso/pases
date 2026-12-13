#!/usr/bin/env python3
"""
urbe_login.py — fetch a URBE web auth token (JWT).

    python3 urbe_login.py                # prompts for user + password
    python3 urbe_login.py --user 31545009 --quiet
    python3 urbe_login.py --json         # machine-readable output

The login endpoint returns the JWT in the response's `Authorization` header
(not the body), so the interesting part is `resp.headers["Authorization"]`.

Scope: your own account. It reads credentials interactively, keeps them in
memory only, never writes them to disk, and never logs the token.
"""

import argparse
import base64
import getpass
import json
import sys
import urllib.error
import urllib.request

LOGIN_URL = "https://api.urbe.edu/v1/login/web/init"
TIMEOUT = 30

# Cloudflare in front of api.urbe.edu returns "Error 1010: Access denied" for
# non-browser user agents (verified: Python-urllib -> 1010, Firefox UA -> app).
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64; rv:152.0) Gecko/20100101 Firefox/152.0"


def login(usuario: str, clave: str):
    """POST credentials, return (status, authorization_header, body_bytes)."""
    payload = json.dumps({"usuario": usuario, "clave": clave}).encode("utf-8")
    req = urllib.request.Request(
        LOGIN_URL,
        data=payload,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return resp.status, resp.headers.get("Authorization"), resp.read()
    except urllib.error.HTTPError as err:
        return err.code, err.headers.get("Authorization"), err.read()


def decode_payload(token: str) -> dict:
    """Decode the JWT payload for display only. Never trust this as validation."""
    body = token.split(".")[1]
    body += "=" * (-len(body) % 4)
    return json.loads(base64.urlsafe_b64decode(body))


def main() -> int:
    ap = argparse.ArgumentParser(description="Fetch a URBE auth token.")
    ap.add_argument("--user", help="usuario / cédula (prompted if omitted)")
    ap.add_argument("--json", action="store_true", help="emit JSON")
    ap.add_argument("--quiet", action="store_true", help="print only the token")
    args = ap.parse_args()

    usuario = args.user or input("Usuario: ").strip()
    if not usuario:
        print("error: empty user", file=sys.stderr)
        return 2

    clave = getpass.getpass("Clave: ")
    if not clave:
        print("error: empty password", file=sys.stderr)
        return 2

    status, auth_header, body = login(usuario, clave)

    if status != 200 or not auth_header:
        text = body.decode("utf-8", "replace") if body else ""
        if "1010" in text or "cloudflare" in text.lower():
            print("blocked by Cloudflare (error 1010) — send a browser User-Agent",
                  file=sys.stderr)
            return 3
        # 403 with an empty body is this API's generic "denied" for bad credentials.
        msg = {
            403: "403 — credentials rejected (or account locked/expired)",
            401: "401 — unauthorized",
        }.get(status, f"HTTP {status}")
        print(f"login failed: {msg}", file=sys.stderr)
        if text:
            print(text[:300], file=sys.stderr)
        return 1

    # The header may arrive as "Bearer <jwt>" or as the bare jwt.
    token = auth_header[7:] if auth_header.lower().startswith("bearer ") else auth_header

    if args.json:
        print(json.dumps({"token": token, "authorization": auth_header}))
        return 0
    if args.quiet:
        print(token)
        return 0

    print(f"OK (HTTP {status})")
    print(f"Authorization: {auth_header}\n")
    try:
        claims = decode_payload(token)
        print("claims:")
        for key in ("sub", "idPersona", "identificacion", "primerNombre",
                    "primerApellido", "aud", "exp"):
            if key in claims:
                print(f"  {key}: {claims[key]}")
    except Exception:
        pass  # display only; an undecodable payload is not fatal here
    return 0


if __name__ == "__main__":
    sys.exit(main())
