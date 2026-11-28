"""Apply a JSON edit plan to a new copy of a PPTX/POTX."""
import argparse
import json
import os
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from deck_package import Deck
from validate_deck import package_problems


def positive(value):
    return type(value) is int and value >= 1


def entries(plan_path):
    with plan_path.open(encoding="utf-8-sig") as file:
        plan = json.load(file)
    if not isinstance(plan, dict) or plan.keys() - {"slides", "keep", "sections"}:
        raise ValueError("plan takes slides, optional keep and optional sections")
    sections = plan.get("sections", [])
    if not isinstance(sections, list):
        raise ValueError("sections must be a list")
    last = 0
    names = set()
    for section in sections:
        if (not isinstance(section, dict) or not {"name", "first", "last", "header"} <= section.keys()
                or section.keys() - {"name", "first", "last", "header", "counter_pt"}):
            raise ValueError("each section takes name, first, last, header and optional counter_pt")
        name = section["name"]
        if not isinstance(name, str) or not name.strip() or name != name.strip() or len(name.splitlines()) != 1 or name in names:
            raise ValueError("use a distinct, single-line agenda label for each section")
        if not all(positive(section[key]) for key in ("first", "last")) or not last < section["first"] <= section["last"]:
            raise ValueError("section ranges must be in final slide order without overlap")
        size = section.get("counter_pt", 12)
        if not positive(size) or size > 400:
            raise ValueError("counter_pt must be a positive integer up to 400")
        check_selector(section["header"])
        last = section["last"]
        names.add(name)
    plan.setdefault("slides", [])
    if not isinstance(plan["slides"], list) or not (plan["slides"] or sections):
        raise ValueError("plan requires slides or sections")
    if "keep" in plan and (not isinstance(plan["keep"], list) or not all(map(positive, plan["keep"]))):
        raise ValueError("keep must list original slide numbers")
    for entry in plan["slides"]:
        if not isinstance(entry, dict) or entry.keys() - {"slide", "duplicate", "layout", "after",
                                                           "edits", "notes", "notes_mode"}:
            raise ValueError(f"unknown slide operation: {entry!r}")
        if sum(key in entry for key in ("slide", "duplicate", "layout")) != 1:
            raise ValueError("each entry needs exactly one of slide, duplicate, layout")
        for method in ("slide", "duplicate"):
            if method in entry and not positive(entry[method]):
                raise ValueError(f"{method} must be a 1-based slide number")
        if "layout" in entry:
            layout = entry["layout"]
            if not isinstance(layout, dict) or layout.keys() != {"master", "index"} or not all(map(positive, layout.values())):
                raise ValueError("layout requires positive master and index")
        if "after" in entry and ("slide" in entry or not (positive(entry["after"]) or entry["after"] == "end")):
            raise ValueError("after is for new slides and must be an original slide number or end")
        if "notes_mode" in entry and ("notes" not in entry or entry["notes_mode"] not in ("replace", "append")):
            raise ValueError("notes_mode requires notes and must be replace or append")
        if "notes" in entry and (not isinstance(entry["notes"], list)
                                 or not all(isinstance(note, str) and "\n" not in note and "\r" not in note
                                            for note in entry["notes"])):
            raise ValueError("notes must be a list with one string per paragraph")
        if "duplicate" in entry:
            entry.setdefault("notes", [])
            entry.setdefault("notes_mode", "replace")
        if not isinstance(entry.get("edits", []), list):
            raise ValueError("edits must be a list")
        for edit in entry.get("edits", []):
            check_edit(edit, plan_path.parent)
    return plan


def check_selector(selector):
    if not isinstance(selector, dict) or len(selector) != 1:
        raise ValueError("shape requires one id, name or placeholder selector")
    if "placeholder" in selector:
        placeholder = selector["placeholder"]
        if (not isinstance(placeholder, dict) or not placeholder or placeholder.keys() - {"type", "idx"}
                or ("type" in placeholder and not (isinstance(placeholder["type"], str) and placeholder["type"]))
                or ("idx" in placeholder and not (type(placeholder["idx"]) is int and placeholder["idx"] >= 0))):
            raise ValueError("placeholder requires a type and/or a nonnegative idx")
    elif not (positive(selector.get("id")) or
              isinstance(selector.get("name"), str) and selector["name"]):
        raise ValueError("shape requires a positive id or nonempty name")


def check_edit(edit, base):
    if not isinstance(edit, dict):
        raise ValueError("an edit must be an object")
    check_selector(edit.get("shape"))
    if "picture" in edit:
        if edit.keys() - {"shape", "picture", "fallback"} or not isinstance(edit["picture"], str):
            raise ValueError("a picture edit takes shape, picture and an optional SVG fallback")
        edit["picture"] = (base / edit["picture"]).resolve(strict=True)
        if edit["picture"].suffix.lower() == ".svg":
            if not isinstance(edit.get("fallback"), str) or not edit["fallback"]:
                raise ValueError("an SVG picture requires a matching PNG fallback")
            edit["fallback"] = (base / edit["fallback"]).resolve(strict=True)
        elif "fallback" in edit:
            raise ValueError("a fallback is only used with an SVG picture")
        return
    if edit.keys() - {"shape", "row", "column", "paragraph", "find", "text"} or not isinstance(edit.get("text"), str):
        raise ValueError("a text edit requires text and optional find, paragraph, row and column")
    if "row" in edit or "column" in edit:
        if not (positive(edit.get("row")) and positive(edit.get("column"))):
            raise ValueError("a table cell requires both positive row and column")
    if "paragraph" in edit and not positive(edit["paragraph"]):
        raise ValueError("paragraph must be a 1-based number")
    if "find" in edit and (not isinstance(edit["find"], str) or not edit["find"]):
        raise ValueError("find must be nonempty text")
    if "find" not in edit and "paragraph" not in edit:
        raise ValueError("specify find or a paragraph number")


def needs_powerpoint(plan, original):
    return ("keep" in plan or any(
        "slide" not in entry or
        (entry.get("notes") and not original[entry["slide"]].notes)
        for entry in plan["slides"]
    ))


def ensure_notes(slide):
    # Referencing the notes body and writing a temporary character materializes
    # the notes part even for an empty slide. The subsequent edit replaces it.
    for shape in slide.NotesPage.Shapes.Placeholders:
        if shape.PlaceholderFormat.Type == 2:
            body = shape.TextFrame.TextRange
            if not body.Text:
                body.Text = " "
            return
    raise ValueError("PowerPoint did not expose a speaker-notes body")


def layout_for(presentation, specification):
    master = presentation.Designs(specification["master"]).SlideMaster
    return master.CustomLayouts(specification["index"])


def stage_in_powerpoint(source, scratch, plan):
    import win32com.client

    temporary_input = scratch / ("source" + source.suffix.lower())
    shutil.copy2(source, temporary_input)
    app = win32com.client.DispatchEx("PowerPoint.Application")
    presentation = app.Presentations.Open(str(temporary_input), False, source.suffix.lower() == ".potx", False)
    try:
        originals = {slide.SlideIndex: slide.SlideID for slide in presentation.Slides}
        touched, after_positions = [], {}
        with Deck(source) as deck:
            existing_notes = {int(slide.id) for slide in deck.slides() if slide.notes}
        for entry in plan["slides"]:
            if "slide" in entry:
                target = presentation.Slides.FindBySlideID(originals[entry["slide"]])
            elif "duplicate" in entry:
                target = presentation.Slides.FindBySlideID(originals[entry["duplicate"]]).Duplicate().Item(1)
            else:
                target = presentation.Slides.AddSlide(presentation.Slides.Count + 1, layout_for(presentation, entry["layout"]))
            target_id = target.SlideID
            if "slide" not in entry:
                after = entry.get("after", "end")
                if after == "end":
                    target.MoveTo(presentation.Slides.Count)
                else:
                    anchor_id = after_positions.get(after, originals[after])
                    anchor = presentation.Slides.FindBySlideID(anchor_id).SlideIndex
                    # MoveTo uses the final index, so account for removing the moving slide.
                    target.MoveTo(anchor + (target.SlideIndex > anchor))
                    after_positions[after] = target_id
            if entry.get("notes") and (target_id not in existing_notes):
                ensure_notes(target)
                entry.setdefault("notes_mode", "replace")
                existing_notes.add(target_id)
            touched.append(str(target_id))
        if "keep" in plan:
            preserved = {originals[number] for number in plan["keep"]}
            if any("slide" in entry and originals[entry["slide"]] not in preserved for entry in plan["slides"]):
                raise ValueError("an edited original slide must be listed in keep")
            for number, slide_id in reversed(list(originals.items())):
                if number not in plan["keep"]:
                    presentation.Slides.FindBySlideID(slide_id).Delete()
        staged = scratch / "staged.pptx"
        presentation.SaveAs(str(staged), 24)
        return staged, touched
    finally:
        # Close only the working deck created by this process.
        presentation.Saved = True
        presentation.Close()


def edit(source, output, plan_path, engine="auto"):
    from package_edit import Edits

    source = source.resolve(strict=True)
    output = output.resolve()
    if source.suffix.lower() not in {".pptx", ".potx"} or output.suffix.lower() != ".pptx":
        raise ValueError("use a .pptx or .potx source and a .pptx output")
    if output.exists():
        raise FileExistsError(f"choose a new output filename: {output}")
    if not output.parent.is_dir():
        raise ValueError(f"output directory does not exist: {output.parent}")
    plan = entries(plan_path.resolve(strict=True))
    with Deck(source) as deck:
        if any(part.startswith("_xmlsignatures/") for part in deck.parts):
            raise ValueError("edit a copy prepared through a presentation editor for signed PowerPoint files")
        original = {slide.number: slide for slide in deck.slides()}
    targets = {entry[key] for entry in plan["slides"]
               for key in ("slide", "duplicate", "after") if positive(entry.get(key))}
    targets.update(plan.get("keep", ()))
    if missing := targets - original.keys():
        raise ValueError(f"source deck has no slides numbered {sorted(missing)}")
    native_required = needs_powerpoint(plan, original)
    if engine == "package" and native_required:
        raise ValueError("duplication, adding layouts, keep or creating notes requires the PowerPoint engine")
    engine = "powerpoint" if engine == "powerpoint" or native_required else "package"
    with TemporaryDirectory(prefix=".rpd-", dir=output.parent) as work:
        scratch = Path(work)
        if engine == "powerpoint":
            if os.name != "nt":
                raise ValueError("PowerPoint editing requires Windows, desktop PowerPoint and pywin32")
            staged, touched = stage_in_powerpoint(source, scratch, plan)
        else:
            staged = source
            touched = [original[entry["slide"]].id for entry in plan["slides"]]
        edited = scratch / "result.pptx"
        with Deck(staged) as deck:
            edits = Edits(deck)
            edits.as_pptx()
            slides = {slide.id: slide for slide in deck.slides()}
            for slide_id, entry in zip(touched, plan["slides"], strict=True):
                edits.apply(slides[slide_id], entry)
            for section in plan.get("sections", []):
                edits.section_progress(list(slides.values()), section)
            edits.write(edited)
        with Deck(edited) as deck:
            if problems := package_problems(deck):
                raise ValueError("output failed structural checks:\n" + "\n".join(problems))
        # A no-replace publication after verification also prevents concurrent runs from clobbering.
        if os.name == "nt":
            edited.rename(output)
        else:
            os.link(edited, output)
    return engine


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--engine", choices=("auto", "package", "powerpoint"), default="auto")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        engine = edit(args.source, args.output, args.plan, args.engine)
    except Exception as error:
        parser.exit(1, f"{error}\n")
    print(f"Editor: {engine}\n{args.output.resolve()}")


if __name__ == "__main__":
    main()
