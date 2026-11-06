# AI vs Algorithm: does the label change how much people rely on advice?

UCD MSc group coursework: a within-subjects experiment run in PsychoPy on classmates in Week 10.
Participants estimate the number of dots in an image, then see identical advice labelled either
"An AI system estimated…" or "An algorithm estimated…". The DV is Weight of Advice (WoA).

```
experiment/   PsychoPy experiment: stimuli, conditions, data sync, Builder guide
supabase/     Database schema (run once in the Supabase SQL editor)
admin/        Live statistics page for the session (open index.html in a browser)
analysis/     Final analysis + report figures (python analysis.py <export.csv>)
docs/         Experimenter script, welcome and debrief text
```

## How the data is stored

Every participant's data is saved three times, so a network failure never loses anything:

1. **Supabase**: one shared database for all laptops (the admin page reads from it)
2. **Local JSON + CSV** in `experiment/backup/station<N>/`, written before the upload
3. **PsychoPy's own CSV** in `experiment/data/`

A failed upload is queued in `experiment/backup/pending/` and retried at the start of the next
participant, or manually with `python experiment/datasync.py --flush`. Re-sending is safe:
duplicates are ignored.

## Setup checklist

| # | Step | Who |
|---|---|---|
| 1 | Install [PsychoPy](https://www.psychopy.org/download.html) (standalone) on each station laptop | each laptop owner |
| 2 | Create a free Supabase project, **EU region** | one person |
| 3 | Run `supabase/schema.sql` in the SQL editor | same person |
| 4 | Authentication → Users → Add user (admin email + password, auto-confirm) | same person |
| 5 | Copy `experiment/config.example.json` → `config.json`, fill in the Project URL + publishable key (Settings → API Keys) | each laptop |
| 6 | Build the `.psyexp` following `experiment/BUILDER_GUIDE.md` | 1–2 people |
| 7 | Pilot on someone outside the group (required by the brief) | everyone |
| 8 | Open `admin/index.html`, sign in, check the TEST rows arrive, then delete them | data lead |

`config.json` is git-ignored: never commit keys.

## Regenerating the stimuli

`python experiment/stimuli/generate_stimuli.py` rebuilds the 9 images and 3 conditions files
exactly (fixed random seeds). `experiment/stimuli/stimulus_key.csv` lists each image's true count
and advice for the report.

| Image | True count | Advice | Offset | Block |
|---|---|---|---|---|
| img1 | 172 | 186 | +8% | 1 |
| img2 | 248 | 231 | −7% | 1 |
| img3 | 331 | 361 | +9% | 1 |
| img4 | 412 | 379 | −8% | 1 |
| img5 | 189 | 174 | −8% | 2 |
| img6 | 266 | 290 | +9% | 2 |
| img7 | 352 | 327 | −7% | 2 |
| img8 | 438 | 473 | +8% | 2 |

Version A labels block 1 "AI" and block 2 "algorithm"; version B is the reverse. Trials
interleave the blocks (1, 5, 2, 6, 3, 7, 4, 8), so the label alternates on every trial.

## Analysis

```bash
python3 -m venv .venv            # once
source .venv/bin/activate        # each new Terminal
pip install -r requirements.txt  # once
python analysis/analysis.py trials_export.csv --exclude-flagged
```

The experiment itself does not use this venv: it runs inside PsychoPy standalone, and
`experiment/datasync.py` needs only the Python standard library.

This writes `analysis/results/`: summary statistics (Shapiro–Wilk, paired t-test with Cohen's d,
Wilcoxon), a per-participant table, and figures with SD error bars for the report.
