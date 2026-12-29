# One requirements document per talk

Before planning or changing slides, write `TALK.requirements.json` in the authorized work directory. Keep it separate from the PPTX, notes, chat and plugin. Use UTF-8 and the user's language for the values. Give the user its path. For a revision, preserve the previous file and start the next version from it. Read it after a handoff or context reset.

Copy [the starter document](../assets/requirements.example.json). Replace the example with one entry per independently testable condition. Use stable IDs. Record who asked for what and how to tell whether the final slide meets it. Distinguish direct requests, approved choices, defaults and assumptions in `source`. Keep open questions pending. Avoid turning a suggested example into a permanent constraint.

Capture purpose, audience, scope, exclusions, order, agenda limits, evidence standards, terminology, style and delivery constraints as applicable. For research plans include the speaker's responsibilities and one trace per assigned component from definition and source study to method choice, procedure and expected output. Include an explicit review of Korean noun phrases and bullet hierarchy for Korean talks.

On correction, keep unrelated requirements active. Append a new ID for a change. Mark a replaced entry `retired` only after recording the user's actual instruction in `change_source` and a meaningful explanation of the withdrawal or replacement ID in `review`. Check each newly retired ID against that instruction. Preserve exclusions, Korean checks and parent-child obligations. Preserve the old ID and wording. Set affected entries back to `pending` and clear `reviewed_sha256`. Reuse unaffected checks. Do not seek approval solely to maintain this file.

For example, the first entry in the starter document could become the following after inspecting the slides.

~~~json
{
  "id": "R01",
  "source": "User, initial request",
  "requirement": "Explain the assigned task before introducing prior studies.",
  "status": "verified",
  "evidence": [
    {"slide": 2, "quote": "Specimen identification"},
    {"slide": 4, "quote": "Previous barcode trials"}
  ],
  "review": "Slide 2 assigns the team the initial ID check. Slide 4 compares studies of that same step."
}
~~~

## Process and delivery checks

Use `"evidence_type": "off_slide"` for an independent review, render, saved file or delivery obligation. Record what was done, evidence location, version or reviewer and outcome in `review`. Omit `evidence` and `exclude` for these entries. Check the actual record directly. Keep missing evidence pending. The validator reports these IDs separately and cannot certify a reviewer's judgment. Keep all audience-facing claims under slide checks.

## Final review

1. Save the finished PPTX. Run the command below. The first run reports the file's `pptx_sha256`, pending items and text problems. A pending record must fail. Use `--korean-style` alone for a draft language check. Set `korean_style` to true for Korean slides, including multilingual decks with Korean copy.
2. Read the actual render with notes closed, starting from the user's brief. Judge whether the sequence answers the intended decision before checking individual facts. Check first-use explanations, primary sources, method selection, concrete outputs, exclusions, agenda count and the hierarchy of every authored explanation. Check captions, diagram text, charts and text inside images visually. For edits inspect the changed slides and affected transitions only. Reuse earlier judgments on unchanged material. If independent review was requested, record its findings and resolution separately from self-review.
3. For each active slide item enter `evidence` as a list of final PowerPoint slide numbers and exact excerpts from visible text frames or table paragraphs. For each slide requiring hierarchical bullets, include a supporting line with its parent, e.g. `{"slide": 2, "parent": "ID check", "quote": "Match each label to the register"}`. The child must be one native paragraph level below that parent in the same shape. Check the actual bullet symbols and indents in the render. A figure can use a nearby visible title as its anchor. Describe the visual observation or reasoning in `review`. Use `exclude` for forbidden literal phrases. A negative check can use exclusions alone. A match cannot establish relevance, factual accuracy or visual fit. Keep failed or uncertain items pending.
4. Fix each issue, inspect the affected output, then mark supported items `verified`. After the last save, copy the reviewed PPTX's hash to `reviewed_sha256` and rerun validation. Use the prior document on revisions. Add the applicable [edit and template flags](template-workflow.md). Report the final result and open items. Never change the requirement to match a failed draft.

~~~sh
python scripts/validate_deck.py TALK.pptx --requirements TALK.requirements.json
python scripts/validate_deck.py NEXT.pptx --requirements NEXT.requirements.json --previous-requirements TALK.requirements.json --original TALK.pptx --changed 3
~~~

Use the prior document even for a full rewrite. An edit using both `--original` and `--requirements` requires the prior document or the explicit `--first-record` exception for an undocumented original. Inspect `previous_requirements` in the output and report any skipped comparison. Review `newly_retired_requirements` and `off_slide_requirements` separately from matched slide IDs.

The validator checks active IDs, review fields, file identity, excerpts and exclusions after normalizing Unicode and whitespace within paragraphs. For alternative XML representations it reads the first Choice, falling back when absent. Inspect the rendered representation as well, particularly equations and text split over objects. The Korean ending scan covers changed and new slides for a scoped edit, or all visible slides for a new deck. Hidden shapes, hidden slides and notes cannot supply evidence. Image pixels, chart parts, master text, overlaps and the meaning of a paragraph require visual review. For an exact quotation or a genuine noun flagged in error, record a `verbatim` entry with `slide`, the complete paragraph in `text` and its provenance or linguistic justification in `source`. Keep the exception as narrow as possible.
