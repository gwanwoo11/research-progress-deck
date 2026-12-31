# One requirements document per talk

Before planning or changing slides, write `TALK.requirements.json` in the authorized work directory. Keep it separate from the PPTX, notes, chat and plugin. Use UTF-8 and the user's language for the values. Give the user its path. For a revision, preserve the previous file and start the next version from it. Read it after a handoff or context reset.

Copy [the starter document](../assets/requirements.example.json). Replace the example with one entry per independently testable condition. Use stable IDs. Record who asked for what and how to tell whether the final slide meets it. Distinguish direct requests, approved choices, defaults and assumptions in `source`. Keep open questions pending. Avoid turning a suggested example into a permanent constraint.

Capture purpose, audience, scope, exclusions, order, agenda limits, evidence standards, terminology, style and delivery constraints as applicable. For research plans include the speaker's responsibilities and one trace per assigned component from definition and source study to method choice, procedure and expected output. Include an explicit review of Korean noun phrases and bullet hierarchy for Korean talks.

Use [the chapter record](agenda.md) for the contents and running headers. Keep one active `evidence_type: "agenda"` item for chapter count, grouping, agreed names and order. Record a requested outline approval as a separate `off_slide` process check. Always separate the audience's understanding from the wording and hierarchy tests. For each independently reviewed condition, record the specific observation that supports it. Never assign verified status in a loop, pick a paragraph by position as evidence, or truncate the list when appending an item. Keep validation read-only with respect to the record. Match the report's SHA-256 to the exact file being delivered.

On correction, keep unrelated requirements active. Append a new ID for a change. Mark a replaced entry `retired` only after recording the user's actual instruction in `change_source` and a meaningful explanation of the withdrawal or replacement ID in `review`. Check each newly retired ID against that instruction. Preserve exclusions, Korean checks and parent-child obligations. Preserve the old ID and wording. Set affected entries back to `pending` and clear `reviewed_sha256`. Reuse unaffected checks. Do not seek approval solely to maintain this file.

## Interview record

For new talks, broad updates and rebuilds, maintain the top-level `brief` from the [starter document](../assets/requirements.example.json). Import existing decisions when resuming a talk with an older record. A narrow edit can keep its existing record without adding a brief. Keep any brief already present.

1. Fill known fields from the user's instructions, earlier replies and reliable context. Record the subject in `topic`, audience knowledge in `audience`, the intended outcome in `purpose`, the key message in `focus`, boundaries in `scope`, explanation sequence and depth in `story`, and the source or comparison plan in `evidence`. Keep unresolved decisions blank. Derive ordinary presentation choices from the material. Record delegated choices as concrete assumptions with their source. Never infer consent to a requested approval.
2. Add `"research_choice": ""` only when source review reveals a material choice the user must make. Fill it with the chosen alternative. Add `"outline_approved": false` as soon as advance approval is requested. Set it to `true` only on approval. Invalidate it if the agreed plan needs fresh approval. An approval requirement explicitly withdrawn by the user can be removed with the instruction recorded.
3. Run `python scripts/deck_interview.py TALK.requirements.json` at intake, after every reply and before production. Use the [interview guide](topic-to-deck.md#adaptive-interview) to turn the returned fields into the next useful question. The command reads the record without changing it. It cannot judge whether an answer represents the user's intent.
4. For each round append one object to `brief.rounds`, for example `{"question":"Which comparison matters most?"}`. Record the actual prompt briefly. After the user replies add `"answer":"Compare first-entry errors across workflows"` to that object. Update all resolved fields, including later ones, and preserve consequential decisions in the requirements list with stable IDs and sources. Keep a pending question across interruptions. Never count a short recap as a round.

| Action | Next step |
| --- | --- |
| `ask` | Ask only the listed open fields in one exchange. Research first for a method choice. Show the actual preview for outline approval. |
| `wait` | The last question has no reply. Wait or resume that exchange without starting another round. |
| `ready` | Summarize the settled direction briefly and proceed within the user's scope. |
| `blocked` | Five rounds have elapsed and required input is missing. Identify what remains unresolved, keep the draft pending and await clarification. Never invent approval or start a sixth automatic round. |

The command exits with 0 for ready, 2 for an open decision and 1 for invalid input. Without Python, apply the same steps directly and report the unrun check. The final deck validator rejects open briefs and dropped prior briefs. Legacy records without a brief still support validation.

For example, R01 in the starter document could become the following after inspecting the slides.

~~~json
{
  "id": "R01",
  "source": "User, initial request",
  "requirement": "Explain the assigned task before introducing prior studies.",
  "status": "verified",
  "evidence": [
    {"slide": 3, "quote": "Specimen identification"},
    {"slide": 6, "quote": "Previous barcode trials"}
  ],
  "review": "Slide 3 assigns the team the initial ID check. Slide 6 compares studies of that same step."
}
~~~

## Process and delivery checks

Use `"evidence_type": "off_slide"` for an independent review, render, saved file or delivery obligation. Record what was done, evidence location, version or reviewer and outcome in `review`. Omit `evidence` and `exclude` for these entries. Check the actual record directly. Keep missing evidence pending. The validator reports these IDs separately and cannot certify a reviewer's judgment. Keep all audience-facing claims under slide checks.

## Copy and visual checks

Run `validate_deck.py` with the talk record on the finished PPTX. On an edit, supply the original deck to identify new or changed text boxes. The report identifies the slide, shape and paragraph for suspect copy. Remove unsolicited recaps and invented counterarguments. Put necessary facts in the existing body. Fix faint or compressed text in the layout. The scanner checks explicit formatting, including text below 12 pt (10 pt for metadata and captions), autofit below 85%, line spacing below 80% and tight tracking. Check the actual render for inherited styles, image backgrounds, overflow and anything the wording patterns miss.

Only a specific user request can authorize an otherwise prohibited phrase or added box. Record the exact paragraph in a verified slide requirement's evidence, then add an entry to the top-level `requested_text` array, for example `{"slide": 6, "shape_id": "18", "text": "Summary", "requirement_id": "R6"}`. The exception applies to that paragraph in that shape. Legibility checks still apply. Keep both arrays empty until needed.

The report's `visual_review` lists table, chart and SVG pages. It calls for inspection when three or more consecutive visible slides use tables, or at least three table pages account for half or more of the visible deck. It also flags likely flow or structure tables, figure placement and SVG color choices. These are prompts for judgment. Compare each flagged page with an alternative, including a diagram for a relationship. Redesign it or record the specific reason for keeping it in the requirements file's top-level `visual_review` array, for example `{"slides": [8, 9], "reason": "Readers look up the exact counts by site and age group using the same row labels."}`. Group pages only if the same reason applies. Recheck after reordering or changing slides. Unresolved flags in scope block delivery for records with a brief. Older records receive the inventory for review. Fix missing, unreadable and opaque SVGs in the source artwork.

Inspect the actual charts, diagrams and rendered slides. Check every phrase for necessity, ensure direct wording and verify a readable left-body/right-visual layout unless the approved design calls for a different arrangement. Confirm that charts and tables are editable and the SVG remains transparent. Keep these checks and their reasons outside the slides.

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
