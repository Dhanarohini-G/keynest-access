"""A small, standard HS256 JWT: real tokens that crack like any other.

Kept deliberately strict so the only way in is the weak secret, not a trick:
the verifier accepts alg "HS256" and nothing else, so `none` and a swapped
algorithm are both refused before the signature is even checked.
"""
import base64
import hashlib
import hmac
import json
import time

ALGORITHM = "HS256"


def _b64encode(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _b64decode(segment):
    return base64.urlsafe_b64decode(segment + "=" * (-len(segment) % 4))


def _part(obj):
    return _b64encode(json.dumps(obj, separators=(",", ":"), sort_keys=True).encode())


def _sign(signing_input, secret):
    return hmac.new(secret.encode(), signing_input.encode(), hashlib.sha256).digest()


def issue(payload, secret):
    """Return a signed token for the payload."""
    header = _part({"alg": ALGORITHM, "typ": "JWT"})
    body = _part(payload)
    signature = _b64encode(_sign(f"{header}.{body}", secret))
    return f"{header}.{body}.{signature}"


def verify(token, secret):
    """Return the payload for a valid, unexpired HS256 token, else None."""
    try:
        header_seg, body_seg, signature_seg = token.split(".")
        header = json.loads(_b64decode(header_seg))
        # The one check that makes this a cracking challenge, not an algorithm trick.
        if header.get("alg") != ALGORITHM:
            return None
        expected = _sign(f"{header_seg}.{body_seg}", secret)
        if not hmac.compare_digest(expected, _b64decode(signature_seg)):
            return None
        payload = json.loads(_b64decode(body_seg))
    except (ValueError, KeyError, json.JSONDecodeError):
        return None
    if payload.get("exp") and time.time() > payload["exp"]:
        return None
    return payload


def readable(token):
    """Decode header and payload for display, without checking the signature."""
    try:
        header_seg, body_seg, _ = token.split(".")
        return (json.loads(_b64decode(header_seg)), json.loads(_b64decode(body_seg)))
    except (ValueError, json.JSONDecodeError):
        return None, None
