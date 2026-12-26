# Challenge 4: KeyNest (JWT, weak HMAC secret, medium)

**Organisers only. This file and `solve.py` contain the solution.** The Docker image copies only `app/`.

## Run

    docker build -t keynest . && docker run --rm -p 8004:8000 keynest

Or without Docker: `cd app && pip install -r requirements.txt && python3 app.py`. Either way, open http://127.0.0.1:8004.

Override `BADGE_SECRET`, `BUILD_NAME` and `FLAG` to re-theme. Keep `BUILD_NAME` a clue to `BADGE_SECRET`.

## Player brief

> KeyNest is a co-working space. Every visitor's phone gets a digital access badge — a signed token — that opens doors by tier: day pass, member, staff. The server room is staff only. Your day pass won't open it. Make a badge that will.

## Why this is medium, not a one-liner

`alg:none` is refused, and so is swapping the algorithm (HS384/RS256/etc.): the verifier accepts `HS256` and nothing else, then checks the HMAC. There is no algorithm trick. The real flaw is the **secret**: it's a short, human-chosen word the team never rotated. Players crack it offline and re-sign their own token.

## Solution

1. Visit the site. Open your cookies (DevTools → Application → Cookies): the `badge` cookie is a JSON Web Token. Decode it (jwt.io, `base64`) and you'll see `"tier": "day-pass"`.
2. `/server-room` refuses it (403): the reader checks the `tier` claim, and a day pass isn't staff.
3. Find the secret's clue. `GET /status` leaks the build codename, which is also the signing secret the team never rotated:

       "build": "Open Sesame"

4. Crack the HS256 secret offline. The codename normalises to `opensesame`, which is also in common wordlists, so `hashcat -m 16500` or `john` against your day-pass token recovers it:

       hashcat -m 16500 day_pass.jwt rockyou.txt
       # -> opensesame

5. Forge a staff badge. Take your payload, change `"tier"` to `"staff"`, and re-sign with `opensesame` (jwt.io, `PyJWT`, or [badge.py](app/badge.py)). Set it as the `badge` cookie and open `/server-room`. The flag is on the unlocked page.

`python3 -I solve.py http://127.0.0.1:8004` runs the whole chain (read badge → crack → forge → open).

## Hints, mildest first

1. Look at your `badge` cookie. The three dot-separated parts are a JWT — decode them. The reader checks the signature, so `alg:none` and tampering won't help. What else could be weak?
2. Look at `/status`. What's the build codename?
3. The secret is that codename as one lowercase word. Crack or confirm it with a wordlist (`hashcat -m 16500`), then re-sign your badge with `tier` set to `staff`.

## The flaw and the fix

The signature is verified correctly, but the key is guessable, so anyone who learns it can mint any badge. The fix is a long, random secret (`os.urandom(32)`) that never appears in the build name, the UI, or a status endpoint — and rotating it. Verifying the signature is necessary but not sufficient if the key is weak.

## Deploy to Render

Push this folder to a **private** GitHub repository (it contains the flag and the solution). In Render, choose New > Blueprint, connect the repository, and click Deploy Blueprint. `render.yaml` holds the settings.
