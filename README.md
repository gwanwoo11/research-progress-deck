# Research Progress Deck

An Agent Skill for editable PowerPoint research presentations. Revise a few slides, continue the previous review, or build an update from a different PPTX or POTX template. Includes Korean writing guidance and an editable research presentation template.

[Install with updates](#install-and-update) · [Download the skill ZIP](https://github.com/gwanwoo11/research-progress-deck/releases/latest/download/research-progress-deck.zip) · [Releases and checksums](https://github.com/gwanwoo11/research-progress-deck/releases/latest)

Write skill instructions, reference guides and usage examples in English. The skill asks questions in the user's language and writes slides in the requested presentation language.

## Start with a topic

Research slides are written to be read without the speaker. The skill plans explanatory bullets and their evidence display together. The bullets state what matters and the display lets the reader inspect it.

A rough request such as “Use this folder to make slides for my next lab seminar” is enough to start. For each new talk or substantial rebuild, the skill reads your materials and previous decisions before asking questions. With a complete brief it briefly restates the plan and proceeds. For a targeted edit, it asks only what it needs to make that change.

With an incomplete brief, expect **3–5 short question rounds**, one at a time. The first three cover audience and purpose, key message and scope, then explanation order and evidence. The skill asks you to choose between research findings or methods when that choice affects the talk. If you request approval, the final round previews the outline, a representative slide and key visuals. Answers shape later choices. A single missing detail takes one question, and an answer that settles the rest ends the interview early. You can delegate choices or ask for the outline alone.

A missing experiment stays visible in the draft under the original talk objective. The default layout puts the editable explanation on the left and the visual on the right. Charts and comparison tables use native PowerPoint objects. Flows and complex structures use separately generated, transparent SVGs in the deck palette. Content slides use a compact noun-phrase title, main bullets with supporting detail, and a broad chapter header with a smaller local count such as `2. Research Details 2/7`. Korean copy uses lexical noun endings. For a targeted slide edit, give the slide and requested change directly. [Topic-to-deck workflow](plugins/research-progress-deck/skills/research-progress-deck/references/topic-to-deck.md)

[Agenda checks](plugins/research-progress-deck/skills/research-progress-deck/references/agenda.md) keep detailed topics under conventional chapters. Seven Korean and English presets cover kickoffs, research plans, interim and final reports, academic talks, progress reviews and literature seminars. Approved alternatives take priority. The validator reads the actual contents page and every body header, including local page counts. It reports structural mismatches separately from the author's judgment of relevance.

The [final checks](plugins/research-progress-deck/skills/research-progress-deck/references/requirements.md#copy-and-visual-checks) flag unsolicited recaps, rhetorical disclaimers, extra text boxes, faint or compressed type and repeated tables. Review the indicated slides for a clearer visual and check the rendered result.

The title names the page topic. The figure shows the sequence, relationship or measured difference. The body explains why the team made the change, what the evidence supports or how it affects the next decision. In a progress review, the previous and current work answer the same questions about scope, method or outcome. The opening explains what changed and why the team chose it. When stages depend on one another, a named pipeline shows what each stage passes on. Each detail slide then answers its own question under its stage heading. Labels and highlights on figures show the audience where to look for the evidence. The closing comparison uses today's state as the starting point for the next check.

For new work, the talk shows what the predecessor or relevant existing methods already achieved, what changed, and what the evidence supports. Each progress review opens with a slide comparing the last presentation with this one, criterion by criterion. Its two sides show what was actually reported and what the current evidence adds. A talk about a new contribution at a progress meeting uses both comparisons. These defaults work with the deck skill alone. [Project scope and comparisons](plugins/research-progress-deck/skills/research-progress-deck/references/scope-and-comparisons.md)

## Keep the requirements with the talk

Before authoring, the skill creates a separate UTF-8 `TALK.requirements.json` in the project work folder. Each request keeps its ID through revisions. The final review records the slide, exact text and judgment for each active item. For a research plan, trace each assigned task from its meaning and prior studies to a justified method and a concrete output. [Review procedure](plugins/research-progress-deck/skills/research-progress-deck/references/requirements.md) · [Starter document](plugins/research-progress-deck/skills/research-progress-deck/assets/requirements.example.json)

The record also holds the current brief and interview history. From the skill directory, run `python scripts/deck_interview.py TALK.requirements.json` to see the next decision. The final check flags unanswered questions or a missing required approval. [Interview and resumption rules](plugins/research-progress-deck/skills/research-progress-deck/references/requirements.md#interview-record)

Run `python scripts/validate_deck.py TALK.pptx --requirements TALK.requirements.json` from the skill directory. Add `--previous-requirements OLD.requirements.json` on every revision. For a baseline edit of an undocumented deck only, pass `--first-record` and disclose that no prior record was available. Inspect newly retired IDs and off-slide evidence separately. The command fails on pending checks, missing excerpts, excluded text, a stale PPTX fingerprint or flagged Korean endings. A bare structural check remains available for diagnostics. Inspect the render for readability, bullet hierarchy and scientific meaning.

## Install and update

Choose one installation method per app. The Codex and Claude Code commands below register this public GitHub repository as a marketplace. Both use the same skill from the default branch.

| Installation | How updates reach you |
| --- | --- |
| [Codex](#codex) | Supported clients check Git marketplaces at startup. Restart the client and open a new session to load changes. |
| [Claude Code](#claude-code) | Enable auto-update once for `gwanwoo11-deck` in the Marketplaces tab. |
| [Skills CLI](#skills-cli) | Run `npx skills update research-progress-deck` in the same project. |
| [Downloaded ZIP](#other-installations) | Download and install each new version manually. |

### Codex

Run once in a terminal with a plugin-capable Codex CLI.

~~~sh
codex plugin marketplace add gwanwoo11/research-progress-deck
codex plugin add research-progress-deck@gwanwoo11-deck
~~~

Open a new Codex session and select **Research Progress Deck** in the skill picker. Codex checks configured Git marketplaces in the background at startup. For an immediate check, run `codex plugin marketplace upgrade gwanwoo11-deck` and open a new session. [Codex plugin installation](https://developers.openai.com/plugins/build/plugins)

### Claude Code

~~~sh
claude plugin marketplace add gwanwoo11/research-progress-deck
claude plugin install research-progress-deck@gwanwoo11-deck
~~~

**Enable automatic updates once.** In a Claude Code session, open `/plugin` → **Marketplaces** → **gwanwoo11-deck** and turn on auto-update. Third-party marketplaces start with this setting off. After the first message in an interactive session, Claude Code checks in the background within ten minutes. Use `/reload-plugins` to apply a downloaded update in the current session, or start a new one. Invoke `/research-progress-deck:research-progress-deck`. [Claude Code update settings](https://code.claude.com/docs/en/plugins/install#keep-plugins-updated) · [When the check runs](https://code.claude.com/docs/en/plugins/loading#when-auto-update-runs)

For an immediate update, run `claude plugin marketplace update gwanwoo11-deck` followed by `claude plugin update research-progress-deck@gwanwoo11-deck`.

### Skills CLI

For [Skills CLI](https://www.skills.sh/docs/cli) users, run this in your project and select the agent that will use the skill.

~~~sh
npx skills add gwanwoo11/research-progress-deck --skill research-progress-deck
~~~

Keep the generated `skills-lock.json` with your project. To check the upstream version and update only this skill, run the following commands from that project.

~~~sh
npx skills check research-progress-deck
npx skills update research-progress-deck
~~~

### Move from a clone, copy or linked folder

1. Locate the existing `research-progress-deck` folder in your user or project skills directories (`.agents/skills`, `.codex/skills` or `.claude/skills`). Before pulling the new layout, keep the **whole old checkout** outside those directories. This preserves edited instructions and ignored files such as `assets/local/` and `references/*-profile.md`. For a symlink or Windows junction, detach just the link from the skills directory and keep its target.
2. Install from the marketplace for each app you use. Enable Claude Code auto-update as described above. Check the installation with `codex plugin list` or `claude plugin list`. Start a fresh session and check that the skill appears once. If installation fails, restore the old folder or link to its original location.
3. Keep private templates, profiles and project-specific instructions in your project or another private folder. When invoking the skill, provide the template/profile path. For regular use, record the path in that project's agent instructions. Plugin updates replace the files in the managed cache.

### Other installations

The [latest release](https://github.com/gwanwoo11/research-progress-deck/releases/latest) includes a [standalone skill](https://github.com/gwanwoo11/research-progress-deck/releases/latest/download/research-progress-deck.zip), a [plugin package](https://github.com/gwanwoo11/research-progress-deck/releases/latest/download/research-progress-deck-plugin.zip) and SHA-256 checksums. The plugin archive has `plugin.json` at its root. The standalone archive contains one `research-progress-deck/` folder.

For a file-based Agent Skills host, install the [skill folder](plugins/research-progress-deck/skills/research-progress-deck) with its `SKILL.md`, `agents/`, `references/`, `scripts/` and `assets/`. For a ChatGPT workspace that accepts skill uploads, ZIP that folder and upload it in **Plugins → Skills**. To update an uploaded copy, upload the new skill version through the workspace. [ChatGPT workspace Skills](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) · [Agent Skills standard](https://agentskills.io/specification)

For maintainers, bump the same stable version in [the Codex manifest](plugins/research-progress-deck/plugin.json) and [the Claude Code manifest](plugins/research-progress-deck/.claude-plugin/plugin.json) with each skill change. A push to `main` that changes the package or a marketplace listing runs the [release workflow](.github/workflows/publish.yml). After the tests pass, it publishes both archives and their checksums from the tested commit. Existing release assets stay unchanged. Marketplace clients read the Git repository independently of the ZIP release.

For example: “Use this folder to draft a lab seminar deck in Korean. My colleagues know the old method. Show why we chose the new one and which improvements the data support.” Project notes, data and prior slides are sufficient inputs. The bundled evidence guide covers research framing, source checks and limits on conclusions.

## Register a reusable template

Attach an example PPTX or POTX and invoke the skill, or ask it to analyze the deck as a template. The skill replies with a proposed style and role map. Confirm or correct that proposal, and the skill saves the agreed profile in your project. Later, ask it to use that profile for a new deck. [Analyze, confirm, and save](plugins/research-progress-deck/skills/research-progress-deck/references/template-workflow.md#analyze-confirm-and-save)

For a one-off deck, try a request like this.

> Use Last Review.pptx as the content reference. Create one results slide using the fonts and chart placement from New Template.potx. Include the comparison conditions and sample sizes from Evaluation Results.xlsx, and give the sources of the numbers in the speaker notes.

## Use a manuscript or research notes

Give the skill a manuscript, project notes or source data. It traces claims to evidence and builds an outline around the audience's question. For recurring reviews, the included helper can read an optional local evidence map, check source files and resolve affected slides by ID. All of these steps run from this repository. [Research evidence workflow and example](plugins/research-progress-deck/skills/research-progress-deck/references/scientific-writing.md)

## Runtime

| Action | Requirements |
| --- | --- |
| Inventory, color/term scans and structural validation | Python 3.10+ and its standard library |
| Edit existing text, table cells, embedded PNG/JPEG, SVG with a PNG fallback, or notes in PPTX/POTX | `lxml` |
| Duplicate slides, instantiate a master layout or create a missing notes part with the supplied editor | Windows, desktop PowerPoint, `pywin32` and `lxml` |
| Render previews | `Pillow` and either Windows PowerPoint with `pywin32` or LibreOffice with Poppler (`pdftoppm`) |
| Produce slot-sized figures and compare rendered images | `matplotlib` and `Pillow` for figures, `Pillow` for visual comparisons |

Install the Python packages for your workflow with `python -m pip install lxml Pillow matplotlib`. On Windows with PowerPoint, add `python -m pip install pywin32` for native operations. LibreOffice uses the fonts present where it runs. A host presentation editor can handle operations beyond the supplied package editor.

Run commands beginning with `scripts/` from the [installed skill folder](plugins/research-progress-deck/skills/research-progress-deck). To run the regression tests from the repository root, use `python -m unittest discover -s tests`. For behavioral changes, replay the [rough requests](tests/intent-replay.md) through the interview and any requested outline approval and check the finished deck with the notes closed.

## Contents

- [SKILL.md](plugins/research-progress-deck/skills/research-progress-deck/SKILL.md) defines the workflows and completion criteria.
- [Templates and tools](plugins/research-progress-deck/skills/research-progress-deck/references/template-workflow.md) includes plans and commands for inventory, palette extraction, editing, rendering and verification.
- [Slide rules](plugins/research-progress-deck/skills/research-progress-deck/references/slide-rules.md) and [Korean wording](plugins/research-progress-deck/skills/research-progress-deck/references/korean-wording.md) cover evidence and style.
- [The bundled sample deck](plugins/research-progress-deck/skills/research-progress-deck/assets/progress_review_blank.pptx) provides ten Korean slides with editable tables, figure slots and notes.
