# Native motion review

Use direct original-frame inspection to locate attachment errors, seams, abrupt
transitions, overlap and clearing defects at exact captured times. Use continuous
playback to assess motion through the reviewed interval. Record the coverage and
verdict for each method.

## Open the review in Open RV

When reviewing motion or handing an animation to the user for playback, open the actual clip or timed frames in the visible Open RV desktop viewer by default. Honor a requested viewer, headless run, or plan-only check. Still-image and atlas-layout checks can use their existing image tools.

From the ESIR checkout, use a matching existing `review.json` if one is available. For new media, copy the [video request](../../../../scripts/media-review/examples/video-prepare.json) to task staging and set its source to the actual MP4. For ordered frames, provide a [sequence manifest](../../../../scripts/media-review/README.md#requests) with the authored FPS and holds.

```powershell
# Set $request to the prepared request JSON in task staging.
powershell -ExecutionPolicy Bypass -File scripts/invoke-esir-dev.ps1 -Task media-review -Path $request -PlanOnly -AsJson
$prepared = powershell -ExecutionPolicy Bypass -File scripts/invoke-esir-dev.ps1 -Task media-review -Path $request -AsJson | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or -not $prepared.review) { throw 'Media review preparation failed.' }
python -B scripts/media-review/media_review.py open --review $prepared.review
```

The `open` action returns an acknowledgement from the tagged viewer with its frame and evaluated source. Check it against the intended media. For a user handoff, leave that window open and provide the review manifest for reopening. If desktop launch fails, report the error and any fallback used. Record a motion judgment only for an interval actually watched.

Record inspected frame IDs/ticks, hashes, crop, display scale, playback coverage
and concrete observations in the asset's review evidence. For comparisons, match
capture age or tick offset and record differences in camera, lighting, terrain,
opacity or material. Keep native behavior checks, sampled appearance findings and
continuous motion findings identifiable. Apply the asset's existing integration
and promotion authorization requirements when acting on the review.
