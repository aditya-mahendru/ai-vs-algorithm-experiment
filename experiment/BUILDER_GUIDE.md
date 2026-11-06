# Building the experiment in PsychoPy Builder

Save the `.psyexp` file **in this folder** (`experiment/`) as `ai_vs_algorithm.psyexp`, so that
`datasync.py`, `stimuli/` and `conditions/` sit next to it.

The Python to paste into each Code component is in `code_components.py`, with each block labelled
by routine and tab. Every Code component uses **Code Type: Py**. We run on desktop PsychoPy,
so no JavaScript is needed.

## 1. Experiment settings (gear icon)

| Setting | Value |
|---|---|
| Experiment info | `participant` (blank), `version` (blank, A or B), `station` (1, 2 or 3) |
| Screen | Full-screen ON, units **height** |
| Background colour | `[0.94, 0.93, 0.91]` in rgb1 (matches the images) or leave grey |
| Data | Keep "Save csv file (trial-by-trial)" ON: this is a third copy of the data |

## 2. Flow

```
welcome → practice_loop[ practice_image → practice_est ] → ready
        → trials[ fixation → dot_image → initial_est → advice_final ]
        → trust → funnel → saving → debrief
```

| Loop | Conditions | Type | nReps |
|---|---|---|---|
| `practice_loop` | `conditions/practice.csv` | sequential | 1 |
| `trials` | `$conditions_file` (set in setup code from the version field) | **sequential** (the order is part of the counterbalancing) | 1 |

## 3. Routines and components

Text height 0.035 unless noted. "Button OFF" means the Button component's **Force end of Routine** is unchecked; the code ends the routine once the input is valid.

**welcome**
- `welcome_text` (Text): the instructions from `docs/experimenter_script.md`
- `welcome_btn` (Button "Start", Force end ON)
- `setup_code` (Code): paste *Begin Experiment* block

**practice_image** (duration 4 s)
- `practice_pic` (Image, `$image_file`, size `(0.75, 0.75)`, 0–4 s)

**practice_est**: copy of `initial_est` with components renamed to `p_box`, `p_btn`, `p_hint`. Paste the initial_est code and rename the three names.

**ready**: Text "That was the practice. Now the real task begins." + Button "Continue" (Force end ON)

**fixation** (0.5 s): Text `+`, height 0.08

**dot_image** (4 s)
- `dot_pic` (Image, `$image_file`, size `(0.75, 0.75)`, 0–4 s, *set every repeat*)

**initial_est**
- `initial_q` (Text): "How many dots were in the image?"  pos (0, 0.15)
- `initial_box` (Textbox, editable ON, pos (0, 0), size (0.3, 0.08), letter height 0.05, border on)
- `initial_hint` (Text, empty, pos (0, -0.08), colour dark orange)
- `initial_btn` (Button "Continue", pos (0, -0.2), Button OFF)
- `initial_code` (Code): paste *initial_est* Begin Routine + Each Frame

**advice_final**
- `advice_msg` (Text, `$advice_text`, *set every repeat*, pos (0, 0.2), height 0.045)
- `final_q` (Text): "What is your final estimate?"  pos (0, 0.1)
- `final_box`, `final_hint`, `final_btn`: same layout as initial_est
- `final_code` (Code): paste *advice_final* Begin Routine + Each Frame + End Routine

**trust**
- `trust_ai_q` (Text): "How much do you trust estimates made by an AI system?" pos (0, 0.3)
- `trust_ai_slider` (Slider, ticks `(1,2,3,4,5,6,7)`, labels `Not at all, , , , , , Completely`, granularity 1, style rating, pos (0, 0.2))
- `trust_alg_q` (Text): "How much do you trust estimates made by an algorithm?" pos (0, 0)
- `trust_alg_slider` (same, pos (0, -0.1))
- `trust_hint` (Text, pos (0, -0.22)), `trust_btn` (Button "Continue", pos (0, -0.32), Button OFF)
- `trust_code` (Code): paste *trust* Each Frame
- Randomise which question is on top? **No**: keep it fixed so every participant sees the same screen.

**funnel**
- `funnel_q` (Text): "In a few words, what do you think this study was testing?"
- `funnel_box` (Textbox, editable, size (0.8, 0.2)), `funnel_btn` (Button "Continue", Button OFF)
- `funnel_code` (Code): paste *funnel* Each Frame

**saving** (0.5 s): Text "Saving your responses…" + `save_code` (Code): paste *saving* End Routine

**debrief**
- `debrief_text` (Text): the debrief from `docs/experimenter_script.md`
- `status_text` (Text, `$upload_status`, height 0.02, pos (0.7, -0.45), grey, *set every repeat*)
- Keyboard: `space` ends the routine (the experimenter presses it after reading the status)

## 4. Before the pilot

1. Copy `config.example.json` to `config.json` and paste in the Supabase URL and publishable key.
2. Run the experiment once with participant `TEST-01`, version A, station 1.
3. Check: the status line says "Saved locally + uploaded", a row appears in Supabase, and
   `backup/station1/` has a JSON file and `all_trials.csv`.
4. Turn Wi-Fi off, run `TEST-02`: status should say "offline, will retry". Turn Wi-Fi on and start
   `TEST-03`: TEST-02 uploads automatically at the start.
5. Delete the TEST rows in Supabase (Table editor) before Week 10.

## Things to check in the pilot

- **Textbox focus:** can the participant type straight away, or do they have to click in the box first? If they have to click, tell them so in the instructions.
- **Enter key:** pressing Enter should submit; the Continue button should too.
- **4 seconds:** is it short enough that nobody can count the dots?
- **Instructions:** can the pilot participant follow them without asking you anything?
