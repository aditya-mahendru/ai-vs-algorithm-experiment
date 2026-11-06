# =====================================================================
#  PsychoPy Builder code components: paste each block into the named
#  routine's Code component, in the named tab. Code Type: Py (we run
#  locally on desktop PsychoPy, so no JS translation is needed).
#  Component names used here must match the ones in BUILDER_GUIDE.md.
# =====================================================================


# ---------------------------------------------------------------------
#  Routine: welcome      Code component: setup_code
# ---------------------------------------------------------------------

# --- Before Experiment ---  (module level: do NOT import os/sys in Begin Experiment,
#                               that makes them local to run() and crashes it)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # find datasync.py
from datasync import DataSync, new_session_uid, weight_of_advice, now_iso
import psychopy

# --- Begin Experiment ---

sync = DataSync(base=_thisDir, station=expInfo['station'])
uploaded, still_pending = sync.flush_pending()   # retry anything left from earlier
if uploaded or still_pending:
    print(f"[setup] retried queue: {uploaded} uploaded, {still_pending} pending")

session_uid = new_session_uid()
version = str(expInfo['version']).strip().upper()
if version not in ('A', 'B'):
    raise ValueError("version must be A or B")
conditions_file = os.path.join('conditions', f'version_{version}.csv')
started_at = now_iso()
trial_rows = []
upload_status = ''


# ---------------------------------------------------------------------
#  Routines: initial_est and practice_est (same code, rename the
#  components if you copy it into practice_est)
#  Components: initial_box (Textbox, editable), initial_btn (Button,
#  "Force end of Routine" OFF), initial_hint (Text, empty)
# ---------------------------------------------------------------------

# --- Begin Routine ---
initial_box.text = ''
initial_hint.text = ''
initial_val = None
initial_rt = None

# --- Each Frame ---
_raw = initial_box.text
_enter = '\n' in _raw                     # Enter key inside the textbox
_clean = _raw.replace('\n', '').strip()
if _enter:
    initial_box.text = _clean
_valid = _clean.isdigit() and 0 < int(_clean) < 5000
if _clean and not _valid:
    initial_hint.text = 'Please type a whole number, e.g. 250'
else:
    initial_hint.text = ''
if _valid and (_enter or initial_btn.isClicked):
    initial_val = int(_clean)
    initial_rt = t
    continueRoutine = False


# ---------------------------------------------------------------------
#  Routine: advice_final
#  Components: advice_msg (Text = $advice_text), final_box (Textbox),
#  final_btn (Button, "Force end of Routine" OFF), final_hint (Text)
# ---------------------------------------------------------------------

# --- Begin Routine ---
final_box.text = ''
final_hint.text = ''
final_val = None
final_rt = None

# --- Each Frame ---
_raw = final_box.text
_enter = '\n' in _raw
_clean = _raw.replace('\n', '').strip()
if _enter:
    final_box.text = _clean
_valid = _clean.isdigit() and 0 < int(_clean) < 5000
if _clean and not _valid:
    final_hint.text = 'Please type a whole number, e.g. 250'
else:
    final_hint.text = ''
if _valid and (_enter or final_btn.isClicked) and t > 1.0:   # 1 s minimum: advice must be read
    final_val = int(_clean)
    final_rt = t
    continueRoutine = False

# --- End Routine ---
_woa_raw, _woa = weight_of_advice(initial_val, int(advice), final_val)
row = {
    'session_uid': session_uid,
    'participant': str(expInfo['participant']).strip(),
    'version': version,
    'station': int(expInfo['station']),
    'trial_n': int(trial_n),
    'image': image_id,
    'true_count': int(true_count),
    'label': label,
    'advice': int(advice),
    'initial_est': initial_val,
    'final_est': final_val,
    'woa_raw': _woa_raw,
    'woa': _woa,
    'initial_rt_s': round(initial_rt, 3) if initial_rt is not None else None,
    'final_rt_s': round(final_rt, 3) if final_rt is not None else None,
}
trial_rows.append(row)
for k, v in row.items():                 # also lands in PsychoPy's own CSV
    thisExp.addData(k, v)


# ---------------------------------------------------------------------
#  Routine: trust
#  Components: trust_ai_slider, trust_alg_slider (Slider, ticks 1-7,
#  granularity 1), trust_btn (Button, OFF), trust_hint (Text)
# ---------------------------------------------------------------------

# --- Each Frame ---
_both = (trust_ai_slider.getRating() is not None
         and trust_alg_slider.getRating() is not None)
trust_hint.text = '' if _both else 'Please answer both questions'
if _both and trust_btn.isClicked:
    continueRoutine = False


# ---------------------------------------------------------------------
#  Routine: funnel
#  Components: funnel_box (Textbox, editable), funnel_btn (Button, OFF)
# ---------------------------------------------------------------------

# --- Each Frame ---
if funnel_btn.isClicked and len(funnel_box.text.strip()) >= 3 and t > 2.0:
    continueRoutine = False


# ---------------------------------------------------------------------
#  Routine: saving   (Text "Saving your responses...", duration 0.5 s)
#  Code component: save_code
# ---------------------------------------------------------------------

# --- End Routine ---
session_row = {
    'session_uid': session_uid,
    'participant': str(expInfo['participant']).strip(),
    'version': version,
    'station': int(expInfo['station']),
    'trust_ai': int(trust_ai_slider.getRating()),
    'trust_alg': int(trust_alg_slider.getRating()),
    'funnel': funnel_box.text.strip(),
    'screen_w': int(win.size[0]),
    'screen_h': int(win.size[1]),
    'started_at': started_at,
    'finished_at': now_iso(),
    'psychopy_ver': psychopy.__version__,
}
upload_status = sync.save_and_upload(session_row, trial_rows)


# ---------------------------------------------------------------------
#  Routine: debrief
#  Components: debrief_text (main text), status_text (small, bottom
#  corner, text = $upload_status, "set every repeat") so the
#  experimenter can see whether the upload worked before the next person
# ---------------------------------------------------------------------
