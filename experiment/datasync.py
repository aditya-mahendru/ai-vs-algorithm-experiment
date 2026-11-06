"""
datasync.py: saves every participant's data twice.

  1. Local backup (always, written first): backup/station<N>/<session_uid>.json
     plus one running CSV per laptop: backup/station<N>/all_trials.csv
  2. Supabase (when the network works). If an upload fails, the session stays
     in backup/pending/ and is retried automatically at the start of the next
     participant, or by running:  python datasync.py --flush

Standard library only, so it runs inside standalone PsychoPy without installs.
Keep this file next to the .psyexp file.
"""
import csv
import datetime as _dt
import json
import os
import ssl
import sys
import urllib.error
import urllib.request
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))


def _ssl_context():
    """PsychoPy's bundled Python on macOS often can't see the system
    certificates (CERTIFICATE_VERIFY_FAILED). Prefer certifi's bundle, which
    PsychoPy ships with; fall back to the system default."""
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        pass
    if os.path.exists("/etc/ssl/cert.pem"):          # macOS system bundle
        try:
            return ssl.create_default_context(cafile="/etc/ssl/cert.pem")
        except Exception:
            pass
    return ssl.create_default_context()


SSL_CTX = _ssl_context()

TRIAL_FIELDS = ["session_uid", "participant", "version", "station", "trial_n",
                "image", "true_count", "label", "advice", "initial_est",
                "final_est", "woa_raw", "woa", "initial_rt_s", "final_rt_s"]


def now_iso():
    return _dt.datetime.now(_dt.timezone.utc).isoformat()


def new_session_uid():
    return str(uuid.uuid4())


def weight_of_advice(initial, advice, final):
    """Return (woa_raw, woa_capped). Both None when initial == advice."""
    gap = advice - initial
    if gap == 0:
        return None, None
    raw = (final - initial) / gap
    return raw, max(0.0, min(1.0, raw))


def load_config(base=HERE):
    path = os.path.join(base, "config.json")
    if not os.path.exists(path):
        print("[datasync] config.json not found: local backup only")
        return {}
    with open(path) as f:
        return json.load(f)


def next_session_defaults(base=HERE):
    """Pre-fill for the start-up dialog, so nobody has to remember the last ID.

    station : STATION in config.json (set once per laptop; default 1)
    ID      : S<station>-<n>, n = completed sessions saved on THIS laptop + 1.
              Only finished sessions count, so an aborted run (Escape) reuses its ID.
    version : alternates A/B on each laptop; even stations start on B, so the
              overall split across stations stays within one or two of even.
    """
    cfg = load_config(base)
    station = str(cfg.get("STATION", 1)).strip() or "1"
    folder = os.path.join(base, "backup", "station" + station)
    done = len([f for f in os.listdir(folder) if f.endswith(".json")]) if os.path.isdir(folder) else 0
    try:
        offset = int(station) - 1
    except ValueError:
        offset = 0
    return {"participant": f"S{station}-{done + 1:02d}",
            "version": "AB"[(done + offset) % 2],
            "station": station}


class DataSync:
    def __init__(self, base=HERE, station="0"):
        self.base = base
        self.cfg = load_config(base)
        self.station = str(station)
        self.dir = os.path.join(base, "backup", "station" + self.station)
        self.pending = os.path.join(base, "backup", "pending")
        os.makedirs(self.dir, exist_ok=True)
        os.makedirs(self.pending, exist_ok=True)

    # ---------- local backup ----------
    def save_local(self, session, trials):
        record = {"session": session, "trials": trials}
        path = os.path.join(self.dir, session["session_uid"] + ".json")
        with open(path, "w") as f:
            json.dump(record, f, indent=2)
        master = os.path.join(self.dir, "all_trials.csv")
        new_file = not os.path.exists(master)
        with open(master, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=TRIAL_FIELDS, extrasaction="ignore")
            if new_file:
                w.writeheader()
            w.writerows(trials)
        # queue for upload; removed once Supabase confirms
        with open(os.path.join(self.pending, session["session_uid"] + ".json"), "w") as f:
            json.dump(record, f)
        return path

    # ---------- Supabase ----------
    def _post(self, table, rows):
        """Plain INSERT (allowed by the insert-only security policy).
        Each request is one transaction: all rows are saved, or none are.
        HTTP 409 = these rows are already in the database (an earlier upload
        got through), so it counts as success: retries never duplicate."""
        url = self.cfg.get("SUPABASE_URL", "").rstrip("/")
        # publishable key (sb_publishable_...) or a legacy anon key
        key = self.cfg.get("SUPABASE_KEY") or self.cfg.get("SUPABASE_ANON_KEY", "")
        if not url or not key:
            raise RuntimeError("Supabase not configured")
        req = urllib.request.Request(
            f"{url}/rest/v1/{table}",
            data=json.dumps(rows).encode(),
            # apikey header only: publishable keys are not JWTs, so they must
            # not be sent as "Authorization: Bearer" (works for legacy keys too)
            headers={"apikey": key,
                     "Content-Type": "application/json",
                     "Prefer": "return=minimal"},
            method="POST")
        try:
            with urllib.request.urlopen(req, timeout=8, context=SSL_CTX) as r:
                if r.status not in (200, 201, 204):
                    raise RuntimeError(f"HTTP {r.status}")
        except urllib.error.HTTPError as e:
            if e.code == 409:
                return "duplicate"
            raise
        return "inserted"

    def upload(self, session, trials):
        """Session row goes last: the admin page counts a participant only once
        their session row exists, so a half-finished upload never shows."""
        if trials:
            self._post("trials", trials)
        self._post("sessions", [session])

    def save_and_upload(self, session, trials):
        """Returns a short status string to show the experimenter."""
        self.save_local(session, trials)
        try:
            self.upload(session, trials)
            os.remove(os.path.join(self.pending, session["session_uid"] + ".json"))
            return "Saved locally + uploaded"
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")[:200]
            print("[datasync] upload rejected:", e.code, detail)
            return f"Saved locally - upload rejected ({e.code}), kept for retry"
        except Exception as e:
            print("[datasync] upload failed:", e)
            reason = str(getattr(e, "reason", e))[:60]
            return f"Saved locally - upload failed, will retry ({reason})"

    def flush_pending(self):
        """Retry every queued session. Returns (uploaded, still_pending)."""
        done = 0
        files = sorted(f for f in os.listdir(self.pending) if f.endswith(".json"))
        for name in files:
            path = os.path.join(self.pending, name)
            try:
                with open(path) as f:
                    rec = json.load(f)
                self.upload(rec["session"], rec["trials"])
                os.remove(path)
                done += 1
            except Exception as e:
                print("[datasync] retry failed for", name, "-", e)
        left = len([f for f in os.listdir(self.pending) if f.endswith(".json")])
        return done, left


def selftest():
    """Upload one TEST participant and check the security rules. Uses a temp
    folder, so it leaves no files in backup/. Delete the TEST rows afterwards
    in Supabase > Table Editor."""
    import shutil
    import tempfile
    cfg = load_config()
    if not cfg.get("SUPABASE_URL"):
        print("FAIL  config.json is missing or has no SUPABASE_URL")
        return
    tmp = tempfile.mkdtemp()
    shutil.copy(os.path.join(HERE, "config.json"), tmp)
    sync = DataSync(base=tmp, station="9")
    uid = new_session_uid()
    trials = []
    for n, (label, adv) in enumerate([("AI", 186), ("algorithm", 174)], start=1):
        raw, woa = weight_of_advice(150, adv, 170)
        trials.append({"session_uid": uid, "participant": "TEST-selftest", "version": "A",
                       "station": 9, "trial_n": n, "image": f"img{n}", "true_count": 172,
                       "label": label, "advice": adv, "initial_est": 150, "final_est": 170,
                       "woa_raw": raw, "woa": woa, "initial_rt_s": 3.0, "final_rt_s": 2.0})
    session = {"session_uid": uid, "participant": "TEST-selftest", "version": "A", "station": 9,
               "trust_ai": 4, "trust_alg": 5, "funnel": "self-test", "screen_w": 0, "screen_h": 0,
               "started_at": now_iso(), "finished_at": now_iso(), "psychopy_ver": "selftest"}
    ok = True
    try:
        sync.upload(session, trials)
        print("PASS  upload: 1 TEST session + 2 trials inserted")
    except urllib.error.HTTPError as e:
        ok = False
        body = e.read().decode(errors="replace")[:300]
        print(f"FAIL  upload rejected (HTTP {e.code}): {body}")
        if "PGRST205" in body or "does not exist" in body:
            print("      -> the tables are missing: run supabase/schema.sql in the SQL editor")
    except Exception as e:
        ok = False
        print("FAIL  upload error:", e)
    if ok:
        try:
            r1 = sync._post("trials", trials)
            r2 = sync._post("sessions", [session])
            if r1 == r2 == "duplicate":
                print("PASS  re-upload of the same rows rejected as duplicates (no double counting)")
            else:
                ok = False
                print(f"FAIL  re-upload was inserted again ({r1}, {r2}): unique constraints missing?")
        except Exception as e:
            ok = False
            print("FAIL  re-upload:", e)
    key = cfg.get("SUPABASE_KEY") or cfg.get("SUPABASE_ANON_KEY", "")
    url = cfg["SUPABASE_URL"].rstrip("/")
    try:
        req = urllib.request.Request(f"{url}/rest/v1/trials?select=id&limit=5", headers={"apikey": key})
        with urllib.request.urlopen(req, timeout=8, context=SSL_CTX) as r:
            rows = json.loads(r.read() or b"[]")
        if rows:
            print(f"NOTE  the public key can READ data ({len(rows)} rows): public read is on "
                  "(supabase/allow_public_read.sql). Run its undo lines to make it private again.")
        else:
            print("PASS  the public key cannot read data (insert-only; the admin page signs in)")
    except urllib.error.HTTPError as e:
        print(f"PASS  the public key cannot read data (HTTP {e.code})")
    shutil.rmtree(tmp, ignore_errors=True)
    print("\nAll good: Supabase is ready." if ok else "\nSomething needs fixing (see above).")
    print("Delete the TEST-selftest rows in Supabase > Table Editor (trials and sessions) when done.")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    elif "--flush" in sys.argv:
        up, left = DataSync().flush_pending()
        print(f"Uploaded {up} queued session(s); {left} still pending.")
    else:
        print(__doc__)
