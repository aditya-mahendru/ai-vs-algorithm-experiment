# Experimenter script

Read the same words to every participant. Do not explain the hypothesis or mention AI vs
algorithm until the debrief.

## Greeter

1. "Hi, thanks for taking part. It takes about five minutes."
2. Hand over the consent sheet. Participation is voluntary, you can stop at any time, and only an anonymous ID is recorded.
3. Take the next ID and version from the rotation sheet: `S1-01 A`, `S2-02 B`, `S3-03 A`, `S1-04 B`, …
   (the station number is part of the ID, and versions alternate A, B in order of arrival).
4. Walk the participant to that station and tell the runner the ID and version.

## Station runner

1. Start the experiment, type the ID, version and station, and press OK.
2. Say: "You'll see some images of dots for a few seconds. Estimate how many there are.
   You'll then see an estimate from another source and can change your answer if you want.
   There are no trick questions. Please don't count out loud or use your fingers on the screen."
3. Step back so you can't see the screen. Don't comment on answers.
4. When the debrief screen appears, check the small status text in the corner:
   - "Saved locally + uploaded": all good.
   - "offline, will retry": fine; the data is on the laptop and will upload later. Tell the data lead.
5. Press space to close.

## On-screen welcome text

> In this study you will estimate the number of dots in a series of images.
> Each image is shown for only four seconds, so give your best estimate rather than counting.
> After each estimate you will see an estimate from another source, and you can then give a
> final estimate. There is one practice round first.

## On-screen debrief text

> Thank you for taking part.
> This study looked at whether the label given to an automated source changes how much people
> rely on its advice. Every estimate you saw was set in advance by the researchers. Only the
> label ("an AI system" or "an algorithm") changed between trials, and no real AI system was used.
> Please don't discuss the study with classmates who haven't taken part yet.
> Your responses are anonymous. If you would like your data removed, tell an experimenter now.

## Data lead

- Keep the admin page open (`admin/index.html`) and watch the station table and data checks.
- Flag any participant whose funnel answer shows they guessed the manipulation.
- If a participant asks to withdraw, note their ID; delete their rows in Supabase and the
  local backups after the session.
