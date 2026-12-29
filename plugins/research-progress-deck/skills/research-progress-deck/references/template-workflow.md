# Templates and tools

1. **Choose the editable base.** A PPTX supplies editable slides. A POTX supplies themed masters and layouts and may include example slides. Save a PPTX for delivery. Use separate decks and research materials as content sources. Use PDFs as visual references or obtain their PowerPoint source.
2. **Identify roles and slots.** Run `python scripts/deck_inventory.py TEMPLATE --include-text` to see the dimensions, master/layout indices, slide IDs, shape names and IDs, placeholders, editable objects, table cells and notes. Geometry may be inherited. Group coordinates are local. The palette command distinguishes literal RGB colors and theme references. Check rendered colors when overrides or transforms affect them.
   For a full talk, locate the section header separately from the page topic and global page number. Reserve two runs in that header for the agenda label and its local count. For slides with explanatory content, identify the exact body placeholder or template text frame and inspect its paragraph hierarchy. Duplicate the matching layout and replace those paragraphs in place. Check the representative body text in the rendered template before using it throughout a deck.

3. **Choose a representative slide or layout** for each role needed, such as a cover, study design, comparison diagram, chart, table or milestone. For repeated use, follow the confirmation workflow below. The bundled Korean sample has ten slides and editable figure and table layouts. Keep the relevant ones and replace exemplar text, notes and images. Match the evidence to the slot. Use a table layout for comparable criteria, or a figure layout for a structure the audience needs to trace. Keep the explanatory paragraphs in the template's body area.
4. **Preserve the appropriate formatting.** When importing across decks, choose PowerPoint's **Keep Source Formatting** or **Use Destination Theme** according to the requested design. A deck has one slide dimension, so refit slides from templates with different proportions. Check redistribution rights before adding externally sourced logos, fonts and images to a public template.

## Analyze, confirm, and save

1. **Analyze the example.** Read the attached PPTX or POTX without modifying it. Inventory the slide dimensions, masters, layouts, fonts, colors and editable objects. Inspect representative previews when possible. Identify which slides demonstrate reusable roles and which details belong only to the example. For layout-only POTX files, use the master layouts as evidence.
2. **Reply with a proposal.** Summarize the observed style and any uncertainties. Show a short role map with the source slide number or master and layout, the slots to replace and the elements to keep. Propose any deck-language or chart conventions separately from what you observed. Include the profile name and intended project location. Use the host's choice picker to ask for approval or a correction and wait for the reply. When registering a template as part of a new talk, coordinate this decision with the researched outline as described in [topic-to-deck planning](topic-to-deck.md). Keep the proposal in the reply and leave any saved profile untouched.
3. **Save after confirmation.** Apply the user's confirmed choices and corrections. If a correction requires a new design decision, show that part for confirmation. Save the agreed mapping as a Markdown profile under `templates/<name>.md` within the project's authorized persistent workspace, or at the location the user specifies. Keep the source deck available by reference. If the user requests a standalone PowerPoint template, also make a clean copy using the approved mapping, remove sample-specific content and verify it before delivery. Report the saved file and how to invoke it.

### Saved profile

Include the profile name, source deck location or an available reference, the source version or SHA-256, page size, fonts, palette and any confirmed display conventions. Record reusable roles, their slide IDs and display numbers or master/layout identifiers, editable slot IDs or names, and elements to preserve. Include only the approved style and mapping. Leave example text, data and notes in the source deck unless the user explicitly requests them in the template.

For later work, use the approved profile and its source deck together. Save in the project, with its existing workspace rules and access scope. When the reference changes, compare the current source with the profile and request confirmation before saving changes that affect the approved layout or style. Use a confirmed profile directly for a one-off edit. For a new talk using the profile, run the [brief check](topic-to-deck.md#adaptive-interview). A complete brief needs only a short recap unless the user requested approval.

## Editing

- Use `edit_deck.py` for existing PPTX/POTX text, table cells, embedded PNG/JPEG/SVG and existing speaker notes. It makes a new PPTX and preserves untouched package parts. It needs lxml and transitional OOXML.
- On Windows with desktop PowerPoint and pywin32, the same command duplicates slides, creates slides from a master layout, retains a subset of the originals and creates missing notes. Use an available presentation editor for cross-deck imports, chart data, empty picture placeholders, additional table rows, fields or rich objects. With another editor, follow the same verification steps.
- Keep required objects editable. Verify independent chart or workbook relationships before changing a duplicated chart, and check links, media, SmartArt, equations and notes after duplication or import.

~~~text
python scripts/edit_deck.py BASE.pptx RESULT.pptx --plan PLAN.json
~~~

~~~json
{
  "slides": [
    {
      "slide": 3,
      "edits": [
        {"shape": {"id": 5}, "paragraph": 2, "text": "Repeated evaluation under the same conditions [1]"}
      ],
      "notes": ["[1] Evaluation record, n=12, paired conditions."]
    },
    {
      "duplicate": 4,
      "after": 4,
      "edits": [
        {"shape": {"id": 5}, "paragraph": 1, "text": "New evaluation results"},
        {"shape": {"id": 6}, "picture": "figure.png"}
      ],
      "notes": ["Evidence from the current experiment record."]
    }
  ]
}
~~~

Each entry takes one of `slide`, `duplicate`, or `layout`. A layout takes `{"master": 1, "index": 2}` using the inventory order. The optional `after` names an original slide number or `"end"`. At the plan level, `"keep": [3, 4]` retains those originals in their original order plus any new slides. An empty list retains only new slides. Omit `keep` to retain all originals.

Supply a shape selector by ID, unique name, or placeholder, for example `{"placeholder": {"type": "title"}}` or `{"placeholder": {"idx": 1}}`. Numbers are 1-based except PowerPoint placeholder indices. Text replacements require an exact `find`, a `paragraph` index, or both. For table cells add `row` and `column`. Picture paths are relative to the plan file. For a vector diagram, export the same artwork and view box as SVG and PNG. Use a picture edit such as `{"shape": {"id": 6}, "picture": "study-design.svg", "fallback": "study-design.png"}`. Both are embedded in one picture slot. Use editable PowerPoint shapes and connectors when the reader needs to move individual elements. Existing notes use append by default. Duplicates replace sample notes by default. Set `"notes_mode": "replace"` to choose replacement on an existing slide.

## Section progress in an edit plan

An optional `sections` list updates existing section headers **after** slide insertion, deletion and reordering. Use the final physical slide numbers and the header selector from the layout inventory. Put the exact displayed agenda heading in `name`, including the approved subsection number and stage name when present. Use nonoverlapping ranges for the displayed headings so each stage starts at 1. Keep the parent on the agenda or in a separate breadcrumb. A plan may contain only sections to restamp a finished deck. This example starts after a cover and agenda.

~~~json
{"sections": [
  {"name": "Introduction", "first": 3, "last": 5, "header": {"placeholder": {"idx": 13}}, "counter_pt": 14},
  {"name": "Background", "first": 6, "last": 7, "header": {"placeholder": {"idx": 13}}, "counter_pt": 14}
]}
~~~

Map every section in the final talk. Exclude cover and agenda from the ranges. The editor counts presented slides in each range and writes the fraction as a separate run in the existing single-paragraph header. Choose a counter size visibly smaller than the inherited section label in the reference render. For mixed layouts with different header slots within a section, use a presentation editor and verify the same local sequence.

## Slot-sized figures

For a flow or complex structure, choose a left-body/right-picture layout when available. Inspect the picture slot with `scripts/deck_inventory.py` and read the actual theme and accents with `python scripts/deck_palette.py TEMPLATE.pptx`. Write a separate diagram script in the working directory. Size the SVG viewBox to the slot aspect ratio, use the deck's colors and leave the canvas transparent. Export the same artwork as a transparent PNG and insert the pair with the picture edit above. Keep the script with the working files. Check the embedded vector and the rendered preview for clipping, label size, contrast and arrow direction. Use native PowerPoint tables and charts with editable data for comparisons and trends.

Use the width and height from the target slot when generating custom data figures. Map figure roles to the deck colors and use `figure_style.style_context(palette=...)` around plot construction. Pass actual event times to `mark_events` and choose the time alignment from the research protocol. Keep the figure's data and source code with the working materials.

## Verification

~~~text
python scripts/render_previews.py RESULT.pptx PREVIEWS --backend auto --slides 3 4
python scripts/validate_deck.py RESULT.pptx --requirements TALK.requirements.json --previous-requirements OLD.requirements.json --original BASE.pptx --changed 3 --strict-assets --placeholders-from TEMPLATE.pptx
python scripts/validate_deck.py RESULT.pptx --requirements TALK.requirements.json --placeholders-from TEMPLATE.pptx
~~~

- Follow the [final review](requirements.md#final-review) to complete the separate record. Use the first validation command for an edit and the second for a new deck. For an undocumented original only, substitute `--first-record` for `--previous-requirements OLD.requirements.json`. For a rebuild with a prior record, add the previous record even without a baseline PPTX.
- The original-deck comparison uses stable slide IDs, checks structural summaries and notes, and optionally compares bytes of linked images, charts and workbooks. `--changed` takes original slide numbers. Use `--allow-reorder` or `--allow-removed` only when the requested edit requires them.
- Use `--placeholders-from` to identify bracketed tokens from the chosen template and `--token` for other exact markers. Numeric citations are allowed by default. Visually inspect example pictures, remaining sample wording and notes. Use explicit tokens if a template mixes bracketed mathematical notation and prompts.
- Use Windows PowerPoint for maximum fidelity or LibreOffice and Poppler as the fallback. Check Korean glyphs, equations, images and charts in the actual render. Use the same renderer for comparison and inspect every changed slide.
- With `--original`, add `--before-previews` and `--after-previews` to compare untouched slides visually. Supply full sets of previews, named with the same prefix. Insertions can legitimately alter position-dependent slide numbers.

[PowerPoint templates](https://support.microsoft.com/en-us/powerpoint/create-and-save-a-powerpoint-template) · [PowerPoint slide import](https://support.microsoft.com/en-us/powerpoint/reuse-import-slides-from-another-presentation)
