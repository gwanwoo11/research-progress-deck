# Build or refresh a talk from research evidence

A topic and project folder, a draft manuscript, or a few research notes are enough to start. Confirm the audience and purpose with the [topic-to-deck workflow](topic-to-deck.md). For each main claim, locate the original observation or primary source, the relevant figure or passage, its comparator and conditions, and the interpretation the evidence supports. Trace unsupported claims back to a missing measurement or source. Write that gap into the draft when it changes what the audience can conclude.

On a subsequent revision, compare the new evidence to the exact result cited before. Check the slides and notes that used it. Preserve the approved scope and template. After moving slides, use the slide identifier from `python scripts/deck_inventory.py DECK.pptx` to resolve their current numbers.

## Turn the research into slide decisions

Start with the question this audience must be able to answer at the end. Use the project objective to set scope. For the opening, establish the wider problem, who faces which difficulty and its consequence, what prior work could already do, and the remaining gap that motivates this study. Attribute earlier work by the author or team name readers will recognize. Name the origin of an adapted method and specify this team's contribution. Verify identity against the source before expanding a name.

For each important claim, collect the exact observation or passage, the reference case, the conditions and the interpretation those facts allow. Use a primary publication for prior work, a design or meeting record for why the team chose a method, and actual study records for what happened. Resolve the study version when earlier slides, a current design and later results coexist. If two sources disagree, compare populations, conditions and measurement windows before using either. Narrow the claim or label the unresolved difference on the affected slide. If a rationale is missing, ask during an existing direction check only when it changes the story; otherwise identify the open question in the draft.

Separate the intended outcome, a constraint on the work, and the rule for declaring success. If a slide says something is required, name who or what imposes the requirement. Describe human difficulty through an observed task, judgment or error. Calibrate scope: an incomplete procedure for some cases is different from having no procedure. Remove an ambiguous secondary objective unless the evidence specifies its target and conditions.

On a metric page, explain what is measured, its unit or denominator, why this definition is useful and the decision it informs. Explain consequential terms and direction before the first numerical comparison. Confirm whether a quantity was used to train a model, grade an outcome, or compare outcomes; each use needs support. On a result page put the bounded finding in the first-level bullet, then the observed criterion and supporting measurement. For example, a survey team can report full coverage of more sites under the same protocol, give the definition of a fully covered site, then compare site counts. An improved mean detection score alone cannot establish full coverage. Give each claim a retrievable locator in the notes; put conditions that change its meaning in the visible body.

For a literature seminar, organize findings by the questions on which the studies agree or differ. For a kickoff, show the proposed criterion and how it will be checked. For a single-slide edit, apply these checks to the affected claim and its dependencies within the authorized scope.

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
