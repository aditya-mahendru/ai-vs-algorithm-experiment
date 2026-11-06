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
import sys
import urllib.error
import urllib.request
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))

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
    def _post(self, table, rows, conflict):
        url = self.cfg.get("SUPABASE_URL", "").rstrip("/")
        key = self.cfg.get("SUPABASE_ANON_KEY", "")
        if not url or not key:
            raise RuntimeError("Supabase not configured")
        req = urllib.request.Request(
            f"{url}/rest/v1/{table}?on_conflict={conflict}",
            data=json.dumps(rows).encode(),
            headers={"apikey": key,
                     "Authorization": "Bearer " + key,
                     "Content-Type": "application/json",
                     # re-sending the same rows is ignored, not duplicated
                     "Prefer": "resolution=ignore-duplicates,return=minimal"},
            method="POST")
        with urllib.request.urlopen(req, timeout=8) as r:
            if r.status not in (200, 201, 204):
                raise RuntimeError(f"HTTP {r.status}")

    def upload(self, session, trials):
        """Session row goes last: the admin page counts a participant only once
        their session row exists, so a half-finished upload never shows."""
        if trials:
            self._post("trials", trials, "session_uid,trial_n")
        self._post("sessions", [session], "session_uid")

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
            return "Saved locally - offline, will retry"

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


if __name__ == "__main__":
    if "--flush" in sys.argv:
        up, left = DataSync().flush_pending()
        print(f"Uploaded {up} queued session(s); {left} still pending.")
    else:
        print(__doc__)
