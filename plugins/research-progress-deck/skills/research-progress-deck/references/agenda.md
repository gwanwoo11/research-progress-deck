# Chapter design and verification

## Choose the level

Start with the latest user-approved chapter names and order. When no list is specified, select the presentation type from the occasion and use its preset. From the skill directory, run `python scripts/agenda_presets.py kickoff ko` for Korean or replace `ko` with `en` for English.

| Kind | Default chapters in English |
| --- | --- |
| kickoff | Overview / Research Details / Timeline and Next Steps |
| research_plan | Background and Objectives / Research Scope and Methods / Implementation Plan |
| interim | Research Overview / Work Completed / Key Findings / Next Steps |
| final | Research Overview / Work Completed / Results / Conclusions and Applications |
| academic | Introduction / Methods / Results / Discussion / Conclusion |
| progress | Research Overview / Progress to Date / Key Results / Next Steps |
| literature | Background and Objectives / Literature Review / Comparison and Analysis / Conclusion |

Keep the deck title, broad chapters, optional subsections, page titles and bullets at distinct levels. Show broad chapters on the contents page. For example, a kickoff on field sampling can cover sample collection and instrument calibration inside Research Details. The page titles name the two technical tasks. An approved chapter for completed fieldwork can separate observations from planned methods.

Check the following before authoring and again when expanding or reordering a draft.

- Can someone identify the opening, main work and next steps from the agenda alone?
- Do the headings use parallel, conventional nouns at the same level? Move isolated tasks, study names and technical terms into the page titles.
- Could neighboring headings share one parent? Group them when the audience needs a single account of that work. Keep an explicitly requested distinction between proposed work and work completed.
- Do the actual pages belong under their headings? Inspect the first and last page of each chapter and each transition. Check the substantive sequence independently of the labels.

## One record for authoring and verification

Use the `agenda` object and the single active `evidence_type: "agenda"` requirement in the [starter file](../assets/requirements.example.json). Keep other conditions, such as accessible definitions, bullet hierarchy, evidence and process approvals, under separate IDs. For a deck without a contents page or agenda obligation, omit both agenda entries. A legacy list of planning strings must be converted before final validation.

- Choose `kind`, `language`, the actual contents `slide`, and its ordered `shape_ids` from the inventory. Use one native paragraph per entry, all consistently numbered as `1. Overview` or all unnumbered. Include every chapter. Keep the title and footer out of the list.
- Set `limit` to the agreed maximum, normally five. Supply a specific `source` citing the user instruction or required template when using custom headings, raising the default maximum or omitting pages after the contents from chapter coverage. For an amendment, preserve the previous record and add a fresh `change_source` for changed headings, exclusions or limits.
- Use unnumbered names and ordered, inclusive physical `first` and `last` values. List any separately approved appendix or closing slides in `outside`. Cover each visible body page exactly once. Give `header_id` the running header's shape ID. A chapter may override it. Keep the running header at the top of the page, in one paragraph with two runs such as `2. Research Details` and `  3/7`. Count presented pages, including the first and last page of each chapter. Hidden slides do not contribute to the count.
- Generate the contents and header edits from this record. Recompute the numbering after changes. Keep the approved outline and its actual review separate from the renderer. If outline approval was requested, set `brief.outline_approved` to false until the user's response authorizes production.

## Evidence

Review the rendered chapter groupings. Record the specific reason the chapter boundaries fit this audience under the agenda requirement's `review`. Leave it pending until reviewed. The checker reads the actual headings and headers. No arbitrary slide quote is needed. Prior exact agenda entries may be retained as evidence on the contents page only. Retire superseded combined requirements with an instruction and replacement IDs.

Run [final validation](requirements.md#final-review) against the finished PPTX and previous record. Inspect `agenda.entries`, `agenda.checked_headers`, `agenda.structure_matches` and all top-level problems. This verifies placement, coverage and numbering. Only the content review can establish whether the names and grouping fit the talk. Check the actual render for artwork, inherited positions and text obscured by other shapes.
