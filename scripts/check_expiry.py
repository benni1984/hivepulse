#!/usr/bin/env python3
"""Warn before a certificate or token the workflows depend on runs out.

Run by `.github/workflows/expiry-watch.yml`. Every value comes from the environment; only
names and dates are ever printed. Writes a markdown report to the file named in `REPORT`
and exits 1 when something runs out within `WARN_DAYS`, is already dead, or cannot be read:
a check that stays quiet about what it could not look at is how a certificate expires.
"""
import base64
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from datetime import date, datetime, timezone

WARN_DAYS = 45


def _run(args, data=None):
    return subprocess.run(args, input=data, capture_output=True, check=True).stdout


def pem_end_date(pem: bytes) -> date:
    out = _run(["openssl", "x509", "-noout", "-enddate"], pem).decode()
    # notAfter=Sep 15 21:00:00 2027 GMT
    return datetime.strptime(out.split("=", 1)[1].strip(), "%b %d %H:%M:%S %Y %Z").date()


def _with_file(b64: str, use):
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "secret.bin")
        with open(path, "wb") as handle:
            handle.write(base64.b64decode(b64))
        return use(path)


def ios_certificate(env) -> date:
    def read(path):
        args = ["openssl", "pkcs12", "-in", path, "-nokeys", "-clcerts",
                "-passin", "env:IOS_DIST_CERT_P12_PASSWORD"]
        try:
            return pem_end_date(_run(args))
        except subprocess.CalledProcessError:
            # Keychain exports use RC2, which OpenSSL 3 only reads with -legacy.
            return pem_end_date(_run(args + ["-legacy"]))

    return _with_file(env["IOS_DIST_CERT_P12_BASE64"], read)


def android_keystore(env) -> date:
    def read(path):
        return pem_end_date(_run([
            "keytool", "-exportcert", "-rfc", "-keystore", path,
            "-alias", env["ANDROID_KEY_ALIAS"], "-storepass:env", "ANDROID_KEYSTORE_PASSWORD",
        ]))

    return _with_file(env["ANDROID_KEYSTORE_BASE64"], read)


def _get(url, token):
    request = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {token}", "User-Agent": "expiry-watch"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.headers, json.load(response)


def screenshot_pat(env):
    """None means GitHub reports no expiry date for the token."""
    headers, _ = _get("https://api.github.com/user", env["SCREENSHOT_PAT"])
    raw = headers.get("github-authentication-token-expiration")
    return date.fromisoformat(raw[:10]) if raw else None


def vercel_token(env):
    _, body = _get("https://api.vercel.com/v5/user/tokens/current", env["VERCEL_TOKEN"])
    millis = body["token"].get("expiresAt")
    return datetime.fromtimestamp(millis / 1000, timezone.utc).date() if millis else None


CHECKS = [
    ("Apple distribution certificate", ("IOS_DIST_CERT_P12_BASE64", "IOS_DIST_CERT_P12_PASSWORD"),
     ios_certificate),
    ("Android upload key", ("ANDROID_KEYSTORE_BASE64", "ANDROID_KEYSTORE_PASSWORD", "ANDROID_KEY_ALIAS"),
     android_keystore),
    ("GitHub token SCREENSHOT_PAT", ("SCREENSHOT_PAT",), screenshot_pat),
    ("Vercel token", ("VERCEL_TOKEN",), vercel_token),
]


def evaluate(name, needed, read, env, today):
    """One line of the report, and whether it needs a person."""
    missing = [key for key in needed if not env.get(key)]
    if missing:
        return f"- **{name}**: not checked, {', '.join(missing)} is not set", True
    try:
        expires = read(env)
    except urllib.error.HTTPError as error:
        return f"- **{name}**: refused (HTTP {error.code}); it may already be dead", True
    except Exception as error:  # the type only: a message can carry what was read
        return f"- **{name}**: could not be read ({type(error).__name__})", True
    if expires is None:
        return f"- {name}: no expiry date", False
    left = (expires - today).days
    if left < 0:
        return f"- **{name}**: expired on {expires}", True
    if left <= WARN_DAYS:
        return f"- **{name}**: runs out on {expires}, in {left} days", True
    return f"- {name}: good until {expires}", False


def main(env=None, today=None, checks=None) -> int:
    env = os.environ if env is None else env
    today = today or date.today()
    results = [evaluate(n, k, r, env, today) for n, k, r in (checks or CHECKS)]
    report = "\n".join(line for line, _ in results) + "\n"
    print(report)
    if env.get("REPORT"):
        with open(env["REPORT"], "w", encoding="utf-8") as handle:
            handle.write(report)
    return 1 if any(bad for _, bad in results) else 0


if __name__ == "__main__":
    sys.exit(main())
