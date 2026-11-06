"""
Generates ai_vs_algorithm.psyexp (the PsychoPy Builder file) from code, so the
experiment is reproducible and every routine matches BUILDER_GUIDE.md.

Run with PsychoPy's own Python (or any Python with psychopy installed):
    python build_psyexp.py
Then open ai_vs_algorithm.psyexp in PsychoPy Builder. You can still edit it
there; just remember that re-running this script overwrites it.
"""
import os

from psychopy import experiment
from psychopy.experiment import getAllComponents
from psychopy.experiment.loops import TrialHandler

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "ai_vs_algorithm.psyexp")
C = getAllComponents()
exp = experiment.Experiment()
exp.filename = OUT

# ---------------------------------------------------------------- settings
s = exp.settings.params
s["expName"].val = "ai_vs_algorithm"
s["Experiment info"].val = "{'participant': '', 'version': '', 'station': ''}"   # pre-filled at start-up
s["Full-screen window"].val = True
s["Units"].val = "height"
s["color"].val = "[0.94, 0.93, 0.91]"
s["colorSpace"].val = "rgb1"
s["Enable Escape"].val = True
s["Save csv file"].val = False       # long csv
s["Save wide csv file"].val = True   # PsychoPy's own trial-by-trial copy
s["Save psydat file"].val = False
# Pyglet keyboard: no macOS "Input Monitoring" permission needed on the station
# laptops (PsychToolbox's HID access crashes without it). We only read the
# space bar on the debrief screen, so keyboard timing precision doesn't matter.
s["keyboardBackend"].val = "Pyglet"
# Participants click buttons and sliders, so the cursor must be visible.
# (PsychoPy hides it in Run mode by default; Pilot mode always shows it.)
s["Show mouse"].val = True

DARK = "[0.11, 0.14, 0.2]"
HINT = "[0.66, 0.34, 0.04]"
GREY = "[0.5, 0.5, 0.5]"


def comp(kind, routine, name, **params):
    c = C[kind](exp, parentName=routine.name, name=name)
    # Builder defaults many components to a 1-second duration. Unless a duration
    # is given, keep every component on screen until the routine ends.
    if "stopVal" in c.params and "stopVal" not in params:
        c.params["stopType"].val = "duration (s)"
        c.params["stopVal"].val = ""
    for k, v in params.items():
        if isinstance(v, tuple):          # (value, updates)
            c.params[k].val, c.params[k].updates = v
        else:
            c.params[k].val = v
    routine.addComponent(c)
    return c


def text(routine, name, txt, pos=(0, 0), h=0.035, color=DARK, stop="", wrap=1.2):
    return comp("TextComponent", routine, name, text=txt, pos=str(pos), letterHeight=h,
                color=color, colorSpace="rgb1", wrapWidth=wrap,
                stopType="duration (s)", stopVal=stop)


def button(routine, name, label, pos, force):
    return comp("ButtonComponent", routine, name, text=label, pos=str(pos), size="(0.22, 0.07)",
                letterHeight=0.03, fillColor=DARK, color="[0.98, 0.98, 0.97]", colorSpace="rgb1",
                borderColor=DARK, forceEndRoutine=force, oncePerClick=True)


def textbox(routine, name, pos, size=(0.3, 0.08), h=0.05):
    return comp("TextboxComponent", routine, name, text="", editable=True, pos=str(pos),
                size=str(size), letterHeight=h, color=DARK, colorSpace="rgb1",
                fillColor="[1, 1, 1]", borderColor=DARK, borderWidth=2, alignment="center",
                anchor="center", padding=0.01)


def code(routine, name, **tabs):
    c = C["CodeComponent"](exp, parentName=routine.name, name=name)
    c.params["Code Type"].val = "Py"
    for tab, src in tabs.items():
        c.params[tab.replace("_", " ")].val = src.strip("\n")
    routine.addComponent(c)
    return c


def routine(name):
    r = experiment.routines.Routine(name, exp)
    exp.addRoutine(name, r)
    return r


def estimate_code(box, btn, hint, val, rt, min_t=0.0):
    begin = f"""
{box}.text = ''
{hint}.text = ''
{val} = None
{rt} = None
"""
    frame = f"""
_raw = {box}.text
_enter = '\\n' in _raw                     # Enter key inside the textbox
_clean = _raw.replace('\\n', '').strip()
if _enter:
    {box}.text = _clean
_valid = _clean.isdigit() and 0 < int(_clean) < 5000
if _clean and not _valid:
    {hint}.text = 'Please type a whole number, e.g. 250'
else:
    {hint}.text = ''
if _valid and (_enter or {btn}.isClicked) and t > {min_t}:
    {val} = int(_clean)
    {rt} = t
    continueRoutine = False
"""
    return begin, frame


# ---------------------------------------------------------------- routines
WELCOME = ("In this study you will estimate the number of dots in a series of images.\n\n"
           "Each image is shown for only four seconds, so give your best estimate "
           "rather than counting.\n\n"
           "After each estimate you will see an estimate from another source, and you "
           "can then give a final estimate.\n\nThere is one practice round first.")
DEBRIEF = ("Thank you for taking part.\n\n"
           "This study looked at whether the label given to an automated source changes how "
           "much people rely on its advice. Every estimate you saw was set in advance by the "
           "researchers. Only the label (\"an AI system\" or \"an algorithm\") changed between "
           "trials, and no real AI system was used.\n\n"
           "Please don't discuss the study with classmates who haven't taken part yet. "
           "Your responses are anonymous. If you would like your data removed, tell an "
           "experimenter now.")

welcome = routine("welcome")
text(welcome, "welcome_text", WELCOME, pos=(0, 0.08), h=0.032, wrap=1.1)
button(welcome, "welcome_btn", "Start", (0, -0.35), True)
code(welcome, "setup_code", Before_Experiment="""
# Module-level imports. (Importing os/sys inside "Begin Experiment" would make
# them local to PsychoPy's run() function and crash it.)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # find datasync.py
from datasync import DataSync, new_session_uid, weight_of_advice, now_iso, next_session_defaults
import psychopy

# Pre-fill the start-up dialog with this laptop's next participant ID, version and
# station (counted from its saved sessions), so the runner only has to click OK.
# Any field can still be edited in the dialog.
_orig_DlgFromDict = getattr(gui, 'DlgFromDict', None)
def _prefilled_dlg(dictionary, *args, **kwargs):
    try:
        for _key, _val in next_session_defaults(os.path.dirname(os.path.abspath(__file__))).items():
            if _key in dictionary and not str(dictionary[_key]).strip():
                dictionary[_key] = _val
    except Exception as _e:
        print('[setup] could not pre-fill the dialog:', _e)
    return _orig_DlgFromDict(dictionary, *args, **kwargs)
if _orig_DlgFromDict is not None:
    gui.DlgFromDict = _prefilled_dlg

# Fix for PsychoPy 2026.2.x 'event' keyboard backend: it passes [name, time]
# pairs where a key name is expected, so no key ever matches (Escape, space...).
# Unwrap them, and process every queued key rather than only the first.
from psychopy import event as _event
from psychopy.hardware import keyboard as _kb
_kb_orig_dispatch = _kb.KeyboardDevice.dispatchMessages
def _kb_dispatch(self):
    if _kb.KeyboardDevice._backend != 'event':
        return _kb_orig_dispatch(self)
    for _k in _event.getKeys(modifiers=False, timeStamped=True):
        _name = _k[0] if isinstance(_k, (list, tuple)) else _k
        _resp = self.parseMessage(_name)
        if _resp is not None:
            self.receiveMessage(_resp)
_kb.KeyboardDevice.dispatchMessages = _kb_dispatch
# The event backend never reports key releases, so getKeys(waitRelease=True)
# (PsychoPy's default, used by the Escape check) would filter every key out.
_kb_orig_getkeys = _kb.KeyboardDevice.getKeys
def _kb_getkeys(self, keyList=None, ignoreKeys=None, waitRelease=True, clear=True):
    if _kb.KeyboardDevice._backend == 'event':
        waitRelease = False
    return _kb_orig_getkeys(self, keyList=keyList, ignoreKeys=ignoreKeys,
                            waitRelease=waitRelease, clear=clear)
_kb.KeyboardDevice.getKeys = _kb_getkeys
""", Begin_Experiment="""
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
""")

practice_image = routine("practice_image")
comp("ImageComponent", practice_image, "practice_pic", image=("$image_file", "set every repeat"),
     size="(0.75, 0.75)", stopType="duration (s)", stopVal=4.0, units="height")

practice_est = routine("practice_est")
text(practice_est, "p_q", "Practice: how many dots were in the image?", pos=(0, 0.15))
textbox(practice_est, "p_box", (0, 0))
text(practice_est, "p_hint", "", pos=(0, -0.09), h=0.028, color=HINT)
button(practice_est, "p_btn", "Continue", (0, -0.2), False)
b, f = estimate_code("p_box", "p_btn", "p_hint", "p_val", "p_rt")
code(practice_est, "p_code", Begin_Routine=b, Each_Frame=f)

ready = routine("ready")
text(ready, "ready_text", "That was the practice.\n\nNow the real task begins: 8 images.",
     pos=(0, 0.05), h=0.04)
button(ready, "ready_btn", "Continue", (0, -0.25), True)

fixation = routine("fixation")
text(fixation, "fix_cross", "+", h=0.08, stop=0.5)

dot_image = routine("dot_image")
comp("ImageComponent", dot_image, "dot_pic", image=("$image_file", "set every repeat"),
     size="(0.75, 0.75)", stopType="duration (s)", stopVal=4.0, units="height")

initial_est = routine("initial_est")
text(initial_est, "initial_q", "How many dots were in the image?", pos=(0, 0.15))
textbox(initial_est, "initial_box", (0, 0))
text(initial_est, "initial_hint", "", pos=(0, -0.09), h=0.028, color=HINT)
button(initial_est, "initial_btn", "Continue", (0, -0.2), False)
b, f = estimate_code("initial_box", "initial_btn", "initial_hint", "initial_val", "initial_rt")
code(initial_est, "initial_code", Begin_Routine=b, Each_Frame=f)

# Fake "thinking" screen: identical in both conditions except the source name.
ASKING_S = 2.0
asking = routine("asking")
text(asking, "asking_text", "", pos=(0, 0.0), h=0.045, stop=ASKING_S)
code(asking, "asking_code", Each_Frame="""
asking_text.text = f"Asking {source}" + "." * (1 + int(t * 3) % 3)   # animated dots
""")

advice_final = routine("advice_final")
# The source as a badge: same size, colour and position for both labels.
comp("TextboxComponent", advice_final, "source_badge", text=("$source_title", "set every repeat"),
     editable=False, bold=True, pos="(0, 0.31)", size="(0.46, 0.085)", letterHeight=0.045,
     color="[0.98, 0.98, 0.97]", fillColor=DARK, borderColor=DARK, colorSpace="rgb1",
     alignment="center", anchor="center")
text(advice_final, "advice_line", "estimated this image contains", pos=(0, 0.215), h=0.035)
comp("TextComponent", advice_final, "advice_num", text=("$str(advice) + ' dots'", "set every repeat"),
     pos="(0, 0.145)", letterHeight=0.06, color=DARK, colorSpace="rgb1", wrapWidth=1.0)
text(advice_final, "final_q", "What is your final estimate?", pos=(0, 0.04))
textbox(advice_final, "final_box", (0, -0.06))
text(advice_final, "final_hint", "", pos=(0, -0.15), h=0.028, color=HINT)
button(advice_final, "final_btn", "Continue", (0, -0.26), False)
b, f = estimate_code("final_box", "final_btn", "final_hint", "final_val", "final_rt", min_t=1.0)
code(advice_final, "final_code", Begin_Routine=b, Each_Frame=f, End_Routine="""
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
for _k, _v in row.items():               # also lands in PsychoPy's own CSV
    thisExp.addData(_k, _v)
""")

def trust_screen(rname, question, slider, color):
    r = routine(rname)
    text(r, f"{rname}_q", question, pos=(0, 0.18), h=0.04)
    comp("SliderComponent", r, slider, ticks="(1, 2, 3, 4, 5, 6, 7)",
         labels="'1  Not at all', '2', '3', '4', '5', '6', '7  Completely'", granularity=1.0,
         styles="rating", pos="(0, 0.0)", size="(1.0, 0.04)", letterHeight=0.022,
         color=DARK, fillColor=color, borderColor=DARK, colorSpace="rgb1",
         forceEndRoutine=False)            # Builder default ends the screen on first click
    text(r, f"{rname}_hint", "", pos=(0, -0.14), h=0.028, color=HINT)
    button(r, f"{rname}_btn", "Continue", (0, -0.25), False)
    code(r, f"{rname}_code", Each_Frame=f"""
_rated = {slider}.getRating() is not None
if {rname}_btn.isClicked and not _rated:
    {rname}_hint.text = 'Please choose a number from 1 to 7'
if _rated:
    {rname}_hint.text = ''
if _rated and {rname}_btn.isClicked:
    continueRoutine = False
""")
    return r


# One question per screen: clearer, and no two sliders competing for the mouse.
trust_ai = trust_screen("trust_ai", "How much do you trust estimates made by an AI system?",
                        "trust_ai_slider", "[0.16, 0.47, 0.84]")
trust_alg = trust_screen("trust_alg", "How much do you trust estimates made by an algorithm?",
                         "trust_alg_slider", "[0.92, 0.41, 0.2]")

funnel = routine("funnel")
text(funnel, "funnel_q", "In a few words, what do you think this study was testing?", pos=(0, 0.22))
textbox(funnel, "funnel_box", (0, 0.02), size=(0.9, 0.22), h=0.035)
text(funnel, "funnel_help", "Type a few words, then press Enter or Continue", pos=(0, -0.12),
     h=0.026, color=GREY)
text(funnel, "funnel_hint", "", pos=(0, -0.17), h=0.028, color=HINT)
button(funnel, "funnel_btn", "Continue", (0, -0.25), False)
code(funnel, "funnel_code", Begin_Routine="""
funnel_box.text = ''
funnel_hint.text = ''
funnel_answer = ''
""", Each_Frame="""
_raw = funnel_box.text
_enter = '\\n' in _raw                    # Enter submits, like the number screens
_clean = _raw.replace('\\n', ' ').strip()
if _enter:
    funnel_box.text = _clean
_ok = len(_clean) >= 3
if (_enter or funnel_btn.isClicked) and not _ok:
    funnel_hint.text = 'Please type at least a few words'
elif _ok:
    funnel_hint.text = ''
if _ok and (_enter or funnel_btn.isClicked):
    funnel_answer = _clean
    continueRoutine = False
""")

saving = routine("saving")
text(saving, "saving_text", "Saving your responses…", h=0.04, stop=0.5)
code(saving, "save_code", End_Routine="""
def _int_or_none(x):                     # a missing answer is saved as blank, never a crash
    try:
        return int(x)
    except (TypeError, ValueError):
        return None

session_row = {
    'session_uid': session_uid,
    'participant': str(expInfo['participant']).strip(),
    'version': version,
    'station': int(expInfo['station']),
    'trust_ai': _int_or_none(trust_ai_slider.getRating()),
    'trust_alg': _int_or_none(trust_alg_slider.getRating()),
    'funnel': funnel_answer,
    'screen_w': int(win.size[0]),
    'screen_h': int(win.size[1]),
    'started_at': started_at,
    'finished_at': now_iso(),
    'psychopy_ver': psychopy.__version__,
}
upload_status = sync.save_and_upload(session_row, trial_rows)
""")

debrief = routine("debrief")
text(debrief, "debrief_text", DEBRIEF, pos=(0, 0.05), h=0.03, wrap=1.1)
comp("TextComponent", debrief, "status_text", text=("$upload_status", "set every repeat"),
     pos="(0.55, -0.45)", letterHeight=0.018, color=GREY, colorSpace="rgb1", wrapWidth=0.6)
button(debrief, "debrief_btn", "Finish", (0, -0.33), True)   # experimenter clicks to close
comp("KeyboardComponent", debrief, "debrief_key", allowedKeys="'space'", forceEndRoutine=True,
     store="nothing")                                          # space as a backup

# ---------------------------------------------------------------- flow
order = [welcome, practice_image, practice_est, ready, fixation, dot_image,
         initial_est, asking, advice_final, trust_ai, trust_alg, funnel, saving, debrief]
for i, r in enumerate(order):
    exp.flow.addRoutine(r, i)

practice_loop = TrialHandler(exp, name="practice_loop", loopType="sequential", nReps=1,
                             conditionsFile="conditions/practice.csv")
trials_loop = TrialHandler(exp, name="trials", loopType="sequential", nReps=1,
                           conditionsFile="$conditions_file")
# positions count the flow entries; loops are inserted from the back so the
# earlier indices stay valid
exp.flow.addLoop(trials_loop, startPos=4, endPos=9)      # fixation..advice_final
exp.flow.addLoop(practice_loop, startPos=1, endPos=3)    # practice_image..practice_est

exp.saveToXML(OUT)
print("wrote", OUT)
