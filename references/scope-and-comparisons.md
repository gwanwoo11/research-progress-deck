# Establish the scope and comparison

## What belongs in this talk?

Start with the project objective and period or release that the talk covers. Inspect the brief or roadmap, prior deliverables or presentations, and current design, implementation, evaluation and decision records as available. Follow references across the project's workstreams. A dated chart may be useful evidence for one stream. Its availability does not establish the scope of the talk.

Before the first choice, give the user a compact map of the starting point, material workstreams, their dependencies or intermediate milestones, the available evidence and the main open question. Use the project's own terms. With only a topic, give a provisional map based on the question and label the unknowns. Distinguish proposed avenues of investigation from work actually performed.

Use the purpose question for the confirmed topic to offer one direction that tells the whole project story. Give the other a genuinely different audience decision or emphasis, while retaining the context needed to judge it. Explain what each puts in the foreground and what it compresses. At outline approval, place each material workstream in the main talk, appendix, or an explicit deferral with a reason. Keep essential transitions and the decisive comparison in the main talk. A short slot calls for grouping and variable depth. Expand to finer detail when time and evidence warrant it.

## What is the comparison?

Choose the reference that answers the audience's question. Name it by method, version, date or meeting. A template can supply layouts while another file supplies the historical record.

- **New contribution.** Identify the predecessor actually used and any materially different existing approach relevant to the claimed contribution. Show what it already achieved, the constraint it left, what was retained or changed, and the evidence for the consequence or tradeoff. Use a design record to establish a change in topology. Use comparable measurements to establish a performance gain. Distinguish a project-local improvement from a claim of novelty across the field.
- **Progress since a meeting.** Locate the last presentation for the same audience, using meeting dates, the agenda or minutes to distinguish delivered slides from later drafts. For a PPTX, use `scripts/deck_inventory.py PRIOR.pptx --include-text` to inspect slide text, tables and notes. Inspect figure-bearing slides visually. Extract the prior reported state, commitments and unresolved items. Pair each consequential item with current dated evidence, and identify work added since the meeting. Distinguish completed, ongoing, blocked, superseded and unknown where the distinction matters. Retain an unchanged blocker or slipped commitment if it affects the decision.
- **Both.** An established capability can be new to the team this period. Keep the claims and dates distinct. Work already reported at the prior meeting counts as prior state even if it is new relative to the legacy approach. Make room for both comparisons within the approved sections, for example the incumbent design in Background and progress since the last review at the start of Results.

For each central comparison, plan the old state, the current state, the material difference, why it matters, and evidence for each side. When multiple predecessors are relevant, identify which one is the baseline for each claim and why. Keep exact locators in notes (for example, prior deck date and slide number, current run or design record). Put the reference and the difference on the visible slide. Match units, workload, denominator, measurement window and protocol before computing a numerical change. Show a regression or tradeoff when present. Where conditions differ, label them and identify what would establish a fair comparison.

If the prior deck is missing, look for dated minutes or an earlier release and say what that source establishes. An earlier release can support a version comparison. Use a meeting record to establish what was presented. If neither side is documented, preserve the requested comparison in the draft, name the missing source or measurement and show only the supported state. Fold a consequential choice between plausible references into an existing question round.

## What will the audience see?

After any required opening, orient the audience to the named baseline and the changes that matter to its decision. Give the supporting detail where each change is explained. For a routine review this can be the first substantive slide, or the opening of Results when the user prescribes a section order.

For a progress review spanning past commitments and future work, use the opening comparison again after the plan. Reuse the workstream names, row order and visual positions. At the opening pair the last commitment with today's evidence. At the close keep today's state as the shared reference and pair it with the remaining work and its verification. A reader should be able to follow one commitment across both pages. For a single-slide update, put all three states in one aligned view.

Use a comparison table when several properties or commitments can be read across the same cases or periods. Use aligned diagrams for structural changes, a paired chart for a quantitative pattern, or a dated milestone sequence when timing is central. Put the comparison close to the relevant contribution or decision. In the outline, name the reference, change to be shown, visual and slide or section. On the rendered main slides, check that a reader can tell what existed before, what was done this period or introduced by the project, and what remains unverified. Check the titles together against the project map for workstreams that silently disappeared.
