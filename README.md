# Research Progress Deck

An Agent Skill for editable PowerPoint research presentations. Revise a few slides, continue the previous review, or build an update from a different PPTX or POTX template. Includes Korean writing guidance and an editable research presentation template.

## Start with a topic

Research slides are written to be read without the speaker. The skill plans explanatory bullets and their evidence display together. The bullets state what matters and the display lets the reader inspect it.

A rough request such as “이 폴더로 다음 랩 세미나 PPT 만들어 줘” is enough to start. The skill reads your materials and previous decisions, then turns unresolved choices into concrete alternatives. After the topic is clear, it asks only for missing audience or purpose decisions using a multiple-choice picker. Each option shows how the opening or main comparison would change. Before choosing layouts, it sketches how the opening question leads to the investigation and the evidence that answers it. That explanation accompanies the outline approval. It proposes Introduction and Background lengths with reasons tied to those answers. It investigates the selected direction using project records and primary literature, then shows the proposed contents and key visuals for a second decision. Once approved, it builds and checks the editable deck. A missing experiment stays visible in the draft under the original talk objective. For connections, hierarchy, or study groups it draws the structure on the slide. It uses flow diagrams for sequence, charts for quantitative patterns, and editable tables for side-by-side comparisons and exact lookups. Content slides use a compact noun-phrase title, main bullets with supporting detail, and the most specific approved agenda heading with a smaller local count such as `Introduction 2/3` or `2.1 Sample selection 1/2`. Korean copy uses lexical noun endings. For a targeted slide edit, give the slide and requested change directly. [Topic-to-deck workflow](references/topic-to-deck.md)

The title names the page topic. The figure shows the sequence, relationship or measured difference. The body explains why the team made the change, what the evidence supports or how it affects the next decision. In a progress review, the previous and current work answer the same questions about scope, method or outcome. The opening explains what changed and why the team chose it. When stages depend on one another, a named pipeline shows what each stage passes on. Each detail slide then answers its own question under its stage heading. Labels and highlights on figures show the audience where to look for the evidence. The closing comparison uses today's state as the starting point for the next check.

For new work, the talk shows what the predecessor or relevant existing methods already achieved, what changed, and what the evidence supports. For the next progress meeting, it compares the last presented results and commitments with current records. A talk about a new contribution at a progress meeting uses both comparisons. These defaults work with the deck skill alone. [Project scope and comparisons](references/scope-and-comparisons.md)

## Install and use

| Environment | Setup and invocation |
| --- | --- |
| ChatGPT desktop local skills and Codex (desktop, CLI, IDE) | Clone the whole folder into `~/.agents/skills/research-progress-deck` or the project's `.agents/skills/research-progress-deck`. Update an existing `~/.codex/skills` installation in place if your client already finds it. Keep one installed copy. Use the desktop skill picker, or `$research-progress-deck` or `/skills` in Codex CLI and IDE. Restart the client if the skill does not appear. |
| ChatGPT Work with workspace-managed Skills | If enabled, go to **Plugins → Skills → Add → Upload from your computer**. Upload a ZIP of the skill folder with its `SKILL.md`, `references/`, `scripts/`, and `assets/`. Use the `@` skill picker. Availability depends on the workspace. Hosted sessions need their own editing and rendering tools. |
| Claude Code | Clone into `~/.claude/skills/research-progress-deck` or the project's `.claude/skills/research-progress-deck`. Invoke `/research-progress-deck`. Claude cloud and Cowork have separate skills setup. |
| Other Agent Skills hosts | Install the entire folder and invoke it through the host's skill picker. `agents/openai.yaml` is optional OpenAI metadata. |

For a new personal install on Windows, run the command for your app.

~~~powershell
git clone https://github.com/gwanwoo11/research-progress-deck.git (Join-Path $env:USERPROFILE '.agents/skills/research-progress-deck')
git clone https://github.com/gwanwoo11/research-progress-deck.git (Join-Path $env:USERPROFILE '.claude/skills/research-progress-deck')
~~~

[OpenAI local skills](https://learn.chatgpt.com/docs/build-skills) · [ChatGPT workspace Skills](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) · [Claude Code skills](https://code.claude.com/docs/en/skills) · [Agent Skills standard](https://agentskills.io/specification)

## Register a reusable template

Attach an example PPTX or POTX and invoke the skill, or ask it to analyze the deck as a template. The skill replies with a proposed style and role map. Confirm or correct that proposal, and the skill saves the agreed profile in your project. Later, ask it to use that profile for a new deck. [Analyze, confirm, and save](references/template-workflow.md#analyze-confirm-and-save)

For a one-off deck, try a request like this.

> 지난 회차.pptx는 내용 참고용입니다. 새 기관 양식.potx의 글꼴과 차트 위치를 사용해 평가 결과.xlsx의 비교 조건과 표본 수를 담은 결과 슬라이드 한 장을 만들어 주세요. 수치 출처는 발표자 노트에 남겨 주세요.

## Use a manuscript or research notes

Give the skill a manuscript, project notes or source data. It traces claims to evidence and builds an outline around the audience's question. For recurring reviews, the included helper can read an optional local evidence map, check source files and resolve affected slides by ID. All of these steps run from this repository. [Research evidence workflow and example](references/scientific-writing.md)

## Runtime

| Action | Requirements |
| --- | --- |
| Inventory, color/term scans and structural validation | Python 3.10+ and its standard library |
| Edit existing text, table cells, embedded PNG/JPEG, SVG with a PNG fallback, or notes in PPTX/POTX | `lxml` |
| Duplicate slides, instantiate a master layout or create a missing notes part with the supplied editor | Windows, desktop PowerPoint, `pywin32` and `lxml` |
| Render previews | `Pillow` and either Windows PowerPoint with `pywin32` or LibreOffice with Poppler (`pdftoppm`) |
| Produce slot-sized figures and compare rendered images | `matplotlib` and `Pillow` for figures, `Pillow` for visual comparisons |

Install the Python packages for your workflow with `python -m pip install lxml Pillow matplotlib`. On Windows with PowerPoint, add `python -m pip install pywin32` for native operations. LibreOffice uses the fonts present where it runs. A host presentation editor can handle operations beyond the supplied package editor.

To run the regression tests from a checkout, use `python -m unittest discover -s tests`. For behavioral changes, replay the [rough requests](tests/intent-replay.md) through outline approval and check the finished deck with the notes closed.

## Contents

- [SKILL.md](SKILL.md) defines the workflows and completion criteria.
- [Templates and tools](references/template-workflow.md) includes plans and commands for inventory, palette extraction, editing, rendering and verification.
- [Slide rules](references/slide-rules.md) and [Korean wording](references/korean-wording.md) cover evidence and style.
- [The bundled sample deck](assets/progress_review_blank.pptx) provides ten Korean slides with editable tables, figure slots and notes.
