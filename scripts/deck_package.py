"""Read slide, layout, master and theme relationships from an OOXML deck."""
import posixpath
from collections import Counter
from dataclasses import dataclass
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET
from zipfile import ZipFile

P = "http://schemas.openxmlformats.org/presentationml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
SLOTS = ("dk1", "lt1", "dk2", "lt2", "accent1", "accent2", "accent3",
         "accent4", "accent5", "accent6", "hlink", "folHlink")
DEFAULT_COLOR_MAP = dict(zip(
    ("bg1", "tx1", "bg2", "tx2", *SLOTS[4:]),
    ("lt1", "dk1", "lt2", "dk2", *SLOTS[4:]),
))
STRICT = {
    "http://purl.oclc.org/ooxml/presentationml/main": P,
    "http://purl.oclc.org/ooxml/drawingml/main": A,
    "http://purl.oclc.org/ooxml/officeDocument/relationships": R,
}


def q(namespace, name):
    return f"{{{namespace}}}{name}"


def local(tag):
    return tag.rsplit("}", 1)[-1]


def relative_target(part, target):
    escaped_path = urlsplit(target).path
    if not escaped_path:
        return part
    path = unquote(escaped_path)
    return posixpath.normpath(posixpath.join(posixpath.dirname(part), path)).lstrip("/")


def relationship_path(part):
    directory, name = posixpath.split(part)
    return posixpath.join(directory, "_rels", name + ".rels")


def paragraph_text(paragraph, normalize_slide_number=False):
    pieces = []
    for node in paragraph:
        if normalize_slide_number and node.tag == q(A, "fld") and node.get("type") == "slidenum":
            pieces.append("[automatic slide number]")
        elif node.tag == q(A, "br"):
            pieces.append("\n")
        elif node.tag == q(A, "t"):
            pieces.append(node.text or "")
        else:
            pieces.extend(item.text or "" for item in node.iter(q(A, "t")))
    return "".join(pieces)


@dataclass(frozen=True)
class Relationship:
    kind: str
    target: str
    external: bool


@dataclass(frozen=True)
class Slide:
    number: int
    id: str
    part: str
    layout: str | None
    master: str | None
    theme: str | None
    notes: str | None


class Deck:
    def __init__(self, path):
        self.path = path

    def __enter__(self):
        self.zip = ZipFile(self.path)
        try:
            self.parts = set(self.zip.namelist())
            self._xml = {}
            self._relationships = {}
            self.presentation = self.related("", "officeDocument") or "ppt/presentation.xml"
            self.xml(self.presentation)
        except Exception:
            self.zip.close()
            raise
        return self

    def __exit__(self, *_):
        self.zip.close()

    def xml(self, part):
        if part not in self._xml:
            tree = ET.fromstring(self.zip.read(part))
            for item in tree.iter():
                if item.tag.startswith("{http://purl.oclc.org/ooxml/"):
                    namespace, name = item.tag[1:].split("}", 1)
                    item.tag = q(STRICT.get(namespace, namespace), name)
                for attr in list(item.attrib):
                    if attr.startswith("{http://purl.oclc.org/ooxml/officeDocument/relationships}"):
                        item.set(q(R, local(attr)), item.attrib.pop(attr))
            self._xml[part] = tree
        return self._xml[part]

    def relationships(self, part):
        if part not in self._relationships:
            info = {}
            rels = relationship_path(part)
            if rels in self.parts:
                for element in self.xml(rels):
                    external = element.get("TargetMode", "").lower() == "external"
                    target = element.attrib["Target"]
                    info[element.attrib["Id"]] = Relationship(
                        element.attrib["Type"].rsplit("/", 1)[-1],
                        target if external else relative_target(part, target),
                        external,
                    )
            self._relationships[part] = info
        return self._relationships[part]

    def related(self, part, kind):
        if part is None:
            return None
        return next((rel.target for rel in self.relationships(part).values()
                     if rel.kind == kind and not rel.external), None)

    def ordered_parts(self, part, parent, child):
        relationships = self.relationships(part)
        path = f"./{q(P, parent)}/{q(P, child)}"
        return [(e.attrib["id"], relationships[e.attrib[q(R, "id")]].target)
                for e in self.xml(part).findall(path)]

    def masters(self):
        return self.ordered_parts(self.presentation, "sldMasterIdLst", "sldMasterId")

    def layouts(self, master):
        return self.ordered_parts(master, "sldLayoutIdLst", "sldLayoutId")

    def slides(self):
        for number, (slide_id, part) in enumerate(
                self.ordered_parts(self.presentation, "sldIdLst", "sldId"), 1):
            layout = self.related(part, "slideLayout")
            master = self.related(layout, "slideMaster")
            yield Slide(number, slide_id, part, layout, master, self.related(master, "theme"),
                        self.related(part, "notesSlide"))

    def size(self):
        size = self.xml(self.presentation).find(q(P, "sldSz"))
        return (int(size.attrib["cx"]), int(size.attrib["cy"])) if size is not None else None

    def theme_colors(self, theme):
        if theme is None:
            return {}
        scheme = self.xml(theme).find(f".//{q(A, 'clrScheme')}")
        if scheme is None:
            return {}
        result = {}
        for slot in scheme:
            if len(slot):
                color = slot[0]
                hex_value = color.get("lastClr") if local(color.tag) == "sysClr" else color.get("val")
                if hex_value and len(hex_value) == 6 and set(hex_value.lower()) <= set("0123456789abcdef"):
                    result[local(slot.tag)] = "#" + hex_value.upper()
        return result

    def color_map(self, slide):
        if slide.master:
            mapping = self.xml(slide.master).find(q(P, "clrMap"))
        else:
            mapping = None
        colors = {**DEFAULT_COLOR_MAP, **(mapping.attrib if mapping is not None else {})}
        for part in (slide.part, slide.layout):
            if part:
                override = self.xml(part).find(q(P, "clrMapOvr"))
                if override is not None:
                    specified = override.find(q(A, "overrideClrMapping"))
                    return {**colors, **specified.attrib} if specified is not None else colors
        return colors

    def colors_used(self, parts):
        counts = Counter()
        for part in dict.fromkeys(part for part in parts if part is not None):
            for item in self.xml(part).iter():
                if item.tag == q(A, "srgbClr") and item.get("val"):
                    counts["#" + item.attrib["val"].upper()] += 1
                if item.tag == q(A, "schemeClr") and item.get("val"):
                    counts["scheme:" + item.attrib["val"]] += 1
        return counts

    def notes_body(self, part):
        if part is None:
            return []
        for shape in self.xml(part).iter(q(P, "sp")):
            marker = shape.find(f"./{q(P, 'nvSpPr')}/{q(P, 'nvPr')}/{q(P, 'ph')}")
            if marker is not None and marker.get("type") == "body":
                body = shape.find(q(P, "txBody"))
                if body is not None:
                    return [paragraph_text(p) for p in body.findall(q(A, "p"))]
        return []
