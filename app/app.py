"""KeyNest: a deliberately vulnerable building-access badge system (weak JWT secret)."""
import json
import os
import secrets as pysecrets
import time

from flask import Flask, make_response, redirect, render_template, request, url_for

import badge

# INTENTIONALLY WEAK: the signing secret is a short, human-chosen word — the launch
# codename the team never rotated. It is HMAC, so alg:none and algorithm confusion
# don't help; the only way in is to crack or guess this offline and re-sign a token.
# The fix is a long random secret (os.urandom) kept out of the build name and the UI.
SECRET = os.environ.get("BADGE_SECRET") or "opensesame"
BUILD = os.environ.get("BUILD_NAME") or "Open Sesame"
FLAG = os.environ.get("FLAG") or "NOVA{4_s3cr3t_1s_0nly_s3cr3t_1f_1ts_str0ng}"

TIERS = {
    "day-pass": "Day pass",
    "member": "Member",
    "staff": "Staff",
}
RANK = {"day-pass": 0, "member": 1, "staff": 2}

# (door, where, tier it needs). A badge opens a door if its tier ranks at or above.
ACCESS_POINTS = [
    ("Front entrance", "Street level, Cannery Lane", "day-pass"),
    ("Lounge & café", "Ground floor", "day-pass"),
    ("Meeting rooms", "Levels 2–3", "member"),
    ("Member studios", "Levels 4–6", "member"),
    ("Server room", "Basement B1", "staff"),
]
YEAR = 365 * 24 * 3600

app = Flask(__name__)


def day_pass():
    """A fresh visitor badge: the lowest tier, signed like any real badge."""
    payload = {
        "sub": "visitor-" + pysecrets.token_hex(3),
        "name": "Guest Visitor",
        "tier": "day-pass",
    }
    return badge.issue(payload, SECRET)


def current_badge():
    token = request.cookies.get("badge", "")
    return token, badge.verify(token, SECRET)


@app.get("/")
def dashboard():
    token, payload = current_badge()
    issued = False
    if payload is None:
        token = day_pass()
        payload = badge.verify(token, SECRET)
        issued = True
    my_rank = RANK.get(payload.get("tier"), -1)
    doors = [
        {"name": name, "where": where, "needs": TIERS[need], "open": my_rank >= RANK[need]}
        for name, where, need in ACCESS_POINTS
    ]
    page = render_template(
        "dashboard.html", payload=payload, doors=doors,
        tiers=TIERS, tier_name=TIERS.get(payload.get("tier"), "Unknown"),
    )
    response = make_response(page)
    if issued:
        # Not HttpOnly on purpose: players are meant to read and tamper with their badge.
        response.set_cookie("badge", token, max_age=YEAR, samesite="Lax")
    return response


@app.get("/server-room")
def server_room():
    _token, payload = current_badge()
    if payload is None:
        return redirect(url_for("dashboard"))
    if payload.get("tier") != "staff":
        return render_template("denied.html", tier_name=TIERS.get(payload.get("tier"), "Unknown")), 403
    return render_template("granted.html", flag=FLAG, payload=payload)


@app.get("/status")
def status():
    """Health endpoint. Leaks more than it should — including the build codename."""
    body = {
        "service": "keynest-badge-gateway",
        "status": "ok",
        "version": "2.4.1",
        "build": BUILD,
        "token_algorithm": badge.ALGORITHM,
        "uptime_seconds": int(time.time()) % 90000,
        "doors_online": 7,
    }
    return app.response_class(json.dumps(body, indent=2) + "\n", mimetype="application/json")


@app.errorhandler(404)
def not_found(_):
    return render_template("404.html"), 404


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 8004)))
