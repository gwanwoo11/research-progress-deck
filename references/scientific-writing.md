# Build or refresh a talk from research evidence

A topic and project folder, a draft manuscript, or a few research notes are enough to start. Confirm the audience and purpose with the [topic-to-deck workflow](topic-to-deck.md). For each main claim, locate the original observation or primary source, the relevant figure or passage, its comparator and conditions, and the interpretation the evidence supports. Trace unsupported claims back to a missing measurement or source. Write that gap into the draft when it changes what the audience can conclude.

On a subsequent revision, compare the new evidence to the exact result cited before. Check the slides and notes that used it. Preserve the approved scope and template. After moving slides, use the slide identifier from `python scripts/deck_inventory.py DECK.pptx` to resolve their current numbers.

## Optional evidence map

For recurring talks you can keep a local JSON file alongside your manuscript or data. The helper included in this skill reads the file, resolves slide locations and reports changes. Build the map from supplied material when tracking helps. A one-off talk can proceed directly from notes and source files.

~~~json
{
  "version": 1,
  "question": "How do the two measurement methods compare?",
  "sources": {"S1": {"path": "data/measurements.csv"}},
  "claims": {
    "C1": {
      "statement": "The paired readings agree within the reported range.",
      "evidence": [{"source": "S1", "locator": "paired readings, rows 2–20"}],
      "uses": [{"path": "decks/update.pptx", "locator": "slide-id:1008 | results table"}]
    }
  }
}
~~~

~~~text
python scripts/science_handoff.py evidence.json decks/update.pptx
~~~

Replace the example ID with the current deck's real slide ID. Paths in the map are relative to the map file. A source entry can also be a simple path string. To check later changes, record the reviewed source file's SHA-256 as an optional `sha256` field alongside its path. Missing sources, changed files, missing slide IDs and unverified sources are reported for review. A matching checksum establishes file identity only. Inspect the actual passage or data before updating a claim. The helper leaves the map and deck untouched.

When the deck has been copied to a different name, pass `--registered-deck PATH` to match its earlier recorded uses. Refresh affected figures, bullets and notes. Update the authorized local map with the verified slide IDs and source checksums after review.
