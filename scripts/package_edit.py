"""Targeted DrawingML edits that preserve unmodified package parts."""
from copy import deepcopy
import hashlib
import posixpath
from pathlib import Path
from zipfile import ZipFile

from lxml import etree as xml

from deck_package import A, P, R, Deck, q, relationship_path

REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
TYPE_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
POTX_TYPE = "application/vnd.openxmlformats-officedocument.presentationml.template.main+xml"
PPTX_TYPE = "application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"
SVG_BLIP_NS = "http://schemas.microsoft.com/office/drawing/2016/SVG/main"
SVG_EXT = "{96DAC541-7B7A-43D3-8B79-37D633B846F1}"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


def child(element, xpath, message):
    found = element.find(xpath)
    if found is None:
        raise ValueError(message)
    return found


def set_text(node, content):
    node.text = content
    if content != content.strip():
        node.set(XML_SPACE, "preserve")
    else:
        node.attrib.pop(XML_SPACE, None)


def edit_paragraph(body, edit):
    paragraphs = body.findall(q(A, "p"))
    index = edit.get("paragraph")
    text = edit["text"]
    if "\n" in text or "\r" in text:
        raise ValueError("text edits accept one paragraph at a time")
    if index is not None:
        if not 1 <= index <= len(paragraphs):
            raise ValueError(f"paragraph {index} is outside 1–{len(paragraphs)}")
        paragraphs = [paragraphs[index - 1]]
    choices = []
    for paragraph in paragraphs:
        if paragraph.find(q(A, "fld")) is not None or paragraph.find(q(A, "br")) is not None:
            continue
        runs = paragraph.findall(f"{q(A, 'r')}/{q(A, 't')}")
        contents = "".join(node.text or "" for node in runs)
        if match := edit.get("find"):
            start = contents.find(match)
            if start >= 0:
                if contents.find(match, start + 1) >= 0:
                    raise ValueError(f"more than one occurrence of {match!r} in a paragraph")
                choices.append((paragraph, runs, start, start + len(match)))
        elif index is not None:
            choices.append((paragraph, runs, 0, len(contents)))
    if len(choices) != 1:
        raise ValueError(f"expected one plain editable paragraph for {edit.get('find', index)!r}; found {len(choices)}")
    paragraph, runs, start, end = choices[0]
    if not runs:
        run = xml.Element(q(A, "r"))
        end_of_paragraph = paragraph.find(q(A, "endParaRPr"))
        paragraph.insert(len(paragraph) if end_of_paragraph is None else paragraph.index(end_of_paragraph), run)
        set_text(xml.SubElement(run, q(A, "t")), text)
        return
    position, inserted = 0, False
    for node in runs:
        original = node.text or ""
        finish = position + len(original)
        if (position < end and finish > start) or (start == end and not inserted and position <= start <= finish):
            before = original[:max(0, start - position)]
            after = original[max(0, end - position):]
            set_text(node, before + (text if not inserted else "") + after)
            inserted = True
        position = finish


def find_shape(root, selector):
    shapes = []
    for properties in root.iter(q(P, "cNvPr")):
        parent = properties.getparent()
        shape = parent.getparent()
        if "placeholder" in selector:
            marker = parent.find(f"./{q(P, 'nvPr')}/{q(P, 'ph')}")
            if marker is None:
                continue
            attrs = {"idx": "0", "type": "obj", **marker.attrib}
            match = all(attrs.get(key) == str(value) for key, value in selector["placeholder"].items())
        else:
            key, value = next(iter(selector.items()))
            match = properties.get(key) == str(value)
        if match and shape.tag not in (q(P, "spTree"), q(P, "sld")):
            shapes.append(shape)
    if len(shapes) != 1:
        raise ValueError(f"expected one shape for {selector}; found {len(shapes)}")
    return shapes[0]


def table_body(shape, row, column):
    table = child(shape, f"./{q(A, 'graphic')}/{q(A, 'graphicData')}/{q(A, 'tbl')}", "shape is not a table")
    rows = table.findall(q(A, "tr"))
    if not 1 <= row <= len(rows):
        raise ValueError(f"table row {row} is outside 1–{len(rows)}")
    cells = rows[row - 1].findall(q(A, "tc"))
    if not 1 <= column <= len(cells):
        raise ValueError(f"table column {column} is outside 1–{len(cells)}")
    cell = cells[column - 1]
    if cell.get("hMerge") in {"1", "true"} or cell.get("vMerge") in {"1", "true"}:
        raise ValueError("target the top-left anchor of a merged cell")
    return child(cell, q(A, "txBody"), "table cell has no text body")


class Edits:
    def __init__(self, deck):
        self.deck = deck
        self.trees = {}
        self.payloads = {}

    def tree(self, part):
        if part not in self.trees:
            parser = xml.XMLParser(resolve_entities=False, no_network=True, strip_cdata=False)
            self.trees[part] = xml.fromstring(self.deck.zip.read(part), parser)
        return self.trees[part]

    def as_pptx(self):
        types = self.tree("[Content_Types].xml")
        for declaration in types.iter(q(TYPE_NS, "Override")):
            if declaration.get("PartName") == "/" + self.deck.presentation:
                kind = declaration.get("ContentType")
                if kind == POTX_TYPE:
                    declaration.set("ContentType", PPTX_TYPE)
                elif kind == PPTX_TYPE:
                    # Leave the source content type bytes untouched for a regular PPTX.
                    self.trees.pop("[Content_Types].xml")
                else:
                    raise ValueError("use a macro-free .pptx or .potx")
                return
        raise ValueError("presentation content type is missing")

    def picture(self, part, shape, file, fallback=None):
        fill = child(shape, f"./{q(P, 'blipFill')}/{q(A, 'blip')}", "shape is not an embedded picture")
        if not fill.get(q(R, "embed")) or fill.get(q(R, "link")):
            raise ValueError("linked pictures and empty picture placeholders require a presentation editor")
        extensions = fill.find(q(A, "extLst"))
        if extensions is not None:
            for extension in list(extensions):
                if extension.get("uri", "").upper() == SVG_EXT and extension.find(q(SVG_BLIP_NS, "svgBlip")) is not None:
                    extensions.remove(extension)
        if any(attr.startswith("{" + R + "}") for node in fill.iterdescendants() for attr in node.attrib):
            raise ValueError("use a presentation editor for pictures with other alternate representations")

        data = Path(file).read_bytes()
        if fallback is not None:
            parser = xml.XMLParser(resolve_entities=False, no_network=True)
            try:
                root = xml.fromstring(data, parser)
            except xml.XMLSyntaxError as error:
                raise ValueError("invalid SVG picture") from error
            if root.tag != "{http://www.w3.org/2000/svg}svg":
                raise ValueError("expected an SVG picture")
            raster = Path(fallback).read_bytes()
            if not raster.startswith(PNG_SIGNATURE):
                raise ValueError("the SVG fallback must be a PNG")
            fill.set(q(R, "embed"), self.image_relationship(part, raster, "png", "image/png"))
            if extensions is None:
                extensions = xml.SubElement(fill, q(A, "extLst"))
            extension = xml.SubElement(extensions, q(A, "ext"), uri=SVG_EXT)
            vector = xml.SubElement(extension, q(SVG_BLIP_NS, "svgBlip"), nsmap={"asvg": SVG_BLIP_NS})
            vector.set(q(R, "embed"), self.image_relationship(part, data, "svg", "image/svg+xml"))
        else:
            if data.startswith(PNG_SIGNATURE):
                ext, mime = "png", "image/png"
            elif data.startswith(b"\xff\xd8\xff"):
                ext, mime = "jpg", "image/jpeg"
            else:
                raise ValueError("picture replacement supports PNG, JPEG or SVG with a PNG fallback")
            fill.set(q(R, "embed"), self.image_relationship(part, data, ext, mime))
            if extensions is not None and not len(extensions):
                fill.remove(extensions)

    def image_relationship(self, part, data, ext, mime):
        media = posixpath.join(posixpath.dirname(self.deck.presentation), "media",
                               f"rpd-{hashlib.sha256(data).hexdigest()}.{ext}")
        if media not in self.deck.parts:
            self.payloads[media] = data
        types = self.tree("[Content_Types].xml")
        declared = any(d.get("Extension", "").lower() == ext and d.get("ContentType") == mime
                       or d.get("PartName") == "/" + media and d.get("ContentType") == mime for d in types)
        if not declared:
            xml.SubElement(types, q(TYPE_NS, "Override"), PartName="/" + media, ContentType=mime)
        relationships = self.tree(relationship_path(part))
        used_ids = {entry.attrib["Id"] for entry in relationships}
        next_id = next(f"rId{n}" for n in range(1, len(used_ids) + 2) if f"rId{n}" not in used_ids)
        xml.SubElement(relationships, q(REL_NS, "Relationship"), Id=next_id,
                       Type=R + "/image", Target=posixpath.relpath(media, posixpath.dirname(part)))
        # Prior relationships may be shared with other shapes.
        return next_id

    def section_progress(self, slides, section):
        if section["last"] > len(slides):
            raise ValueError(f"section {section['name']!r} extends past the final slide")
        group = [slide for slide in slides[section["first"] - 1:section["last"]]
                 if self.deck.xml(slide.part).get("show") not in {"0", "false"}]
        if not group:
            raise ValueError(f"section {section['name']!r} has no presented slides")
        for position, slide in enumerate(group, 1):
            shape = find_shape(self.tree(slide.part), section["header"])
            paragraphs = shape.findall(f"{q(P, 'txBody')}/{q(A, 'p')}")
            if len(paragraphs) != 1 or any(node.tag not in {q(A, "pPr"), q(A, "r"), q(A, "endParaRPr")}
                                           for node in paragraphs[0]):
                raise ValueError(f"slide {slide.number}: select a standalone, single-paragraph section header")
            paragraph = paragraphs[0]
            runs = paragraph.findall(q(A, "r"))
            if runs:
                label = runs[0]
                for other in runs[1:]:
                    paragraph.remove(other)
            else:
                label = xml.Element(q(A, "r"))
                end = paragraph.find(q(A, "endParaRPr"))
                paragraph.insert(paragraph.index(end) if end is not None else len(paragraph), label)
            title = label.find(q(A, "t"))
            if title is None:
                title = xml.SubElement(label, q(A, "t"))
            set_text(title, section["name"])
            counter = deepcopy(label)
            style = counter.find(q(A, "rPr"))
            if style is None:
                style = xml.Element(q(A, "rPr"))
                counter.insert(0, style)
            size = section.get("counter_pt", 12) * 100
            if style.get("sz") is not None and size >= int(style.get("sz")):
                raise ValueError(f"slide {slide.number}: choose a counter_pt smaller than the header")
            style.set("sz", str(size))
            set_text(counter.find(q(A, "t")), f"  {position}/{len(group)}")
            label.addnext(counter)

    def note_body(self, slide):
        if not slide.notes:
            raise ValueError("this slide has no notes part; use the PowerPoint engine to create it")
        root = self.tree(slide.notes)
        for marker in root.iter(q(P, "ph")):
            if marker.get("type") == "body":
                shape = marker.getparent().getparent().getparent()
                return child(shape, q(P, "txBody"), "notes placeholder does not have a text body")
        raise ValueError("this slide has no speaker-notes body")

    def apply(self, slide, entry):
        if entry.get("edits"):
            root = self.tree(slide.part)
            if root.tag != q(P, "sld"):
                raise ValueError("targeted edits require transitional OOXML")
            for edit in entry["edits"]:
                shape = find_shape(root, edit["shape"])
                if "picture" in edit:
                    self.picture(slide.part, shape, edit["picture"], edit.get("fallback"))
                else:
                    body = (table_body(shape, edit["row"], edit["column"]) if "row" in edit
                            else child(shape, q(P, "txBody"), "shape has no text body"))
                    edit_paragraph(body, edit)
        if "notes" in entry and (entry["notes"] or slide.notes):
            body = self.note_body(slide)
            existing = body.findall(q(A, "p"))
            if entry.get("notes_mode", "append") == "replace":
                for paragraph in existing:
                    body.remove(paragraph)
            for line in entry["notes"]:
                paragraph = xml.SubElement(body, q(A, "p"))
                set_text(xml.SubElement(xml.SubElement(paragraph, q(A, "r")), q(A, "t")), line)
            if body.find(q(A, "p")) is None:
                xml.SubElement(body, q(A, "p"))

    def write(self, destination):
        with ZipFile(destination, "w") as target:
            for entry in self.deck.zip.infolist():
                tree = self.trees.get(entry.filename)
                data = (xml.tostring(tree, encoding="UTF-8", xml_declaration=True, standalone=True)
                        if tree is not None else self.deck.zip.read(entry))
                target.writestr(entry, data)
            for part, data in self.payloads.items():
                target.writestr(part, data)
