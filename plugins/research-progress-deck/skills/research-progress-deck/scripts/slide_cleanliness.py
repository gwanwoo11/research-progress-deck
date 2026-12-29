"""Check slide copy, extra text frames and explicit PowerPoint typography."""
import re
import unicodedata

from deck_inventory import bounds, visible_text_shapes
from deck_package import A, P, local, paragraph_text, q


RECAP = re.compile(
    r"^(?:(?:한\s*줄|핵심|최종|전체|내용|결과|발표|오늘의|본\s*연구의)\s*)?"
    r"(?:요약(?:하면|하자면)?(?!\s*통계)|정리(?:하면|하자면)|시사점|핵심\s*메시지|"
    r"한\s*줄\s*(?:정리|결론)|결론적으로|요컨대|(?:key\s+)?take[- ]?aways?|"
    r"bottom line|in short|to sum up|summary|tl;dr)(?:\s|[:：.!·\-]|$)", re.I)
DISCLAIMER = re.compile(
    r"(?:이|가|은|는)\s*아니라|(?:이|가|은|는)\s*아님(?:\s|[.。)]|$)|"
    r"(?:것|뜻|의미|주장|결론|표현|취지)(?:이|은|는)?\s*아니(?:다|며|고|라|므로|에요)|"
    r"(?:의미|뜻|보장|입증|단정|주장)하[는지](?:는|도)?\s*(?:않|것[은이]?\s*아)|"
    r"(?:해석|간주|오해)할\s*수(?:는)?\s*없|"
    r"(?:해석|간주|오해)해(?:서|도)?는?\s*안|"
    r"\b(?:does(?:n't| not) (?:mean|imply|prove)|should not be (?:read|interpreted) as|"
    r"not\b.{1,100}?\bbut\b|not to be confused with)", re.I)
SOURCE = re.compile(r"^(?:출처|자료|근거|source|ref(?:erences?)?)\s*[:：]|\b(?:doi:|https?://)|"
                    r"\(\d{4}[a-z]?\)|\[\d+\]|제\s*\d+.*[절장쪽]", re.I)
CAPTION = re.compile(r"(?:그림|사진|fig(?:ure)?\.?)\s*\d+|^\[.*그림 캡션\]$", re.I)


def normalize(text):
    return " ".join(unicodedata.normalize("NFC", text).split())


def copy_flags(text):
    for line in text.splitlines():
        line = normalize(line)
        label = re.sub(r"^[\s\d.·◆■▶\-–\[\]【】*①-⑳]+", "", line).replace("]", "").replace("】", "")
        if RECAP.search(label):
            yield "unrequested recap"
        if DISCLAIMER.search(line):
            yield "unrequested disclaimer"


def requested_text(record):
    """Only exact, evidenced user requests can authorize editorial exceptions."""
    requested = record.get("requested_text", [])
    if not isinstance(requested, list):
        raise ValueError("requested_text must be a list")
    allowed = set()
    items = {item["id"]: item for item in record.get("requirements", [])}
    for entry in requested:
        if not isinstance(entry, dict):
            raise ValueError("requested_text needs an object for each exception")
        number = entry.get("slide")
        shape = entry.get("shape_id")
        text = entry.get("text")
        item = items.get(str(entry.get("requirement_id")))
        if (type(number) is not int or not isinstance(shape, str) or not shape.isdigit()
                or not isinstance(text, str) or not text.strip() or not item
                or item.get("status") != "verified"
                or not any(e["slide"] == number and normalize(e["quote"]) == normalize(text)
                           for e in item.get("evidence", []))):
            raise ValueError("requested_text needs a slide, shape_id, exact text and verified requirement_id with that quote")
        allowed.add((number, shape, normalize(text)))
    return allowed


def frames(deck, slide):
    root = deck.xml(slide.part)
    if root.get("show") in {"0", "false"}:
        return
    tree = root.find(f"./{q(P, 'cSld')}/{q(P, 'spTree')}")
    if tree is None:
        return
    for shape in visible_text_shapes(tree, include_tables=True):
        prop = shape.find(f"./*/{q(P, 'cNvPr')}")
        marker = shape.find(f"./*/{q(P, 'nvPr')}/{q(P, 'ph')}")
        yield (shape, prop.get("id", "?") if prop is not None else "?",
               prop.get("name", "?") if prop is not None else "?",
               marker.get("type", "obj") if marker is not None else None)


def original_boxes(deck):
    return {slide.id: {sid: (bounds(sh), normalize(paragraph_text(sh)))
                       for sh, sid, _, role in frames(deck, slide)
                       if sh.tag == q(P, "sp") and role is None}
            for slide in deck.slides()}


def rgb(element, palette):
    if element is None or not len(element):
        return None
    color = element[0]
    val = color.get("val", "")
    if local(color.tag) == "schemeClr":
        val = palette.get(val, "").lstrip("#")
    elif local(color.tag) == "prstClr":
        val = {"white": "FFFFFF", "black": "000000"}.get(val, "")
    if not re.fullmatch("[0-9A-Fa-f]{6}", val):
        return None
    values = [int(val[i:i + 2], 16) for i in range(0, 6, 2)]
    for modifier in color:
        kind = local(modifier.tag)
        if kind in {"lumMod", "shade", "lumOff", "tint"}:
            factor = int(modifier.get("val", "0")) / 100000
            if kind == "lumOff":
                values = [min(255, v + 255 * factor) for v in values]
            elif kind == "tint":
                values = [255 - (255 - v) * factor for v in values]
            else:
                values = [v * factor for v in values]
    return values


def background(deck, slide, palette):
    for part in (slide.part, slide.layout, slide.master):
        if not part:
            continue
        root = deck.xml(part)
        bg = root.find(f"./{q(P, 'cSld')}/{q(P, 'bg')}")
        if bg is not None:
            fill = bg.find(f"{q(P, 'bgPr')}/{q(A, 'solidFill')}")
            return rgb(fill, palette) or rgb(bg.find(q(P, "bgRef")), palette)
    return [255, 255, 255]


def template_banner(deck, slide, box):
    """A title over a template image needs a rendered check, not the master fill."""
    if not deck.size() or not box.get("off") or not box.get("ext"):
        return False
    if slide.number != 1 and box["ext"]["cx"] < .5 * deck.size()[0]:
        return False
    middle = box["off"]["y"] + box["ext"]["cy"] / 2
    for part in (slide.layout, slide.part):
        if not part:
            continue
        for pic in deck.xml(part).iter(q(P, "pic")):
            b = bounds(pic)
            if not b or "off" not in b or "ext" not in b:
                continue
            if (b["ext"]["cx"] >= .9 * deck.size()[0]
                    and b["off"]["y"] <= middle <= b["off"]["y"] + b["ext"]["cy"]):
                return True
    return False


def text_flags(body, para, bg, palette, metadata):
    props = body.find(q(A, "bodyPr"))
    fit = props.find(q(A, "normAutofit")) if props is not None else None
    scale = int(fit.get("fontScale", "100000")) / 100000 if fit is not None else 1
    if scale < .85 or (fit is not None and int(fit.get("lnSpcReduction", "0")) >= 20000):
        yield "excessive text shrink"
    pp = para.find(q(A, "pPr"))
    level = int(pp.get("lvl", "0")) + 1 if pp is not None else 1
    default = body.find(f"{q(A, 'lstStyle')}/{q(A, 'lvl' + str(level) + 'pPr')}")
    for style in (pp, default):
        if style is None:
            continue
        line = style.find(q(A, "lnSpc"))
        if line is not None and len(line):
            if line[0].tag == q(A, "spcPct") and int(line[0].get("val")) < 80000:
                yield "compressed line spacing"
            break
    for run in para:
        if run.tag not in {q(A, "r"), q(A, "fld")} or not paragraph_text(run).strip():
            continue
        styles = [run.find(q(A, "rPr"))]
        styles.extend(x.find(q(A, "defRPr")) for x in (pp, default) if x is not None)
        styles = [x for x in styles if x is not None]
        size = next((int(x.get("sz")) / 100 for x in styles if x.get("sz")), None)
        if size is not None and size * scale < (10 if metadata else 12):
            yield f"tiny text ({size * scale:g} pt)"
        if next((int(x.get("spc")) for x in styles if x.get("spc")), 0) <= -100:
            yield "compressed letter spacing"
        fill = next((c for x in styles for c in x if local(c.tag) in {"solidFill", "noFill"}), None)
        if fill is None:
            continue
        alpha = fill.find(f".//{q(A, 'alpha')}")
        if fill.tag == q(A, "noFill") or (alpha is not None and int(alpha.get("val")) < 50000):
            yield "invisible or faint text"
        fg = rgb(fill, palette)
        if fg and bg and (max(abs(a - b) for a, b in zip(fg, bg)) < 45
                          or (min(fg) >= 225 and min(bg) >= 180)):
            yield "low contrast text"


def check_slide(deck, slide, allowed, originals):
    width, height = deck.size() or (0, 0)
    shapes = list(frames(deck, slide))
    if not shapes:
        return
    palette = deck.theme_colors(slide.theme)
    palette.update({key: palette.get(val, "") for key, val in deck.color_map(slide).items()})
    bg = background(deck, slide, palette)
    has_body = any(role in {"body", "obj"} for sh, _, _, role in shapes if sh.tag == q(P, "sp"))
    has_picture = deck.xml(slide.part).find(f".//{q(P, 'pic')}") is not None
    for sh, sid, name, role in shapes:
        full_text = normalize(paragraph_text(sh))
        if not full_text:
            continue
        box = bounds(sh) or {}
        x, y = (box.get("off", {}).get(k) for k in ("x", "y"))
        cx, cy = (box.get("ext", {}).get(k, 0) for k in ("cx", "cy"))
        top = y / height if height and y is not None else None
        page = bool(re.fullmatch(r"\d+(?:\s*/\s*\d+)?", full_text))
        section = top is not None and top < .12 and bool(re.search(r"\d+\s*/\s*\d+$", full_text))
        source = role == "ftr" and bool(SOURCE.search(full_text))
        caption = has_picture and len(full_text) <= 90 and bool(CAPTION.search(full_text))
        metadata = page or section or source or role == "dt"
        is_shape = sh.tag == q(P, "sp")
        banner = is_shape and template_banner(deck, slide, box)
        heading = banner or (top is not None and top <= .12 and cx >= .45 * width
                   and any(int(r.get("sz", "0")) >= 2000 for r in sh.iter(q(A, "rPr"))))
        at_edge = top is not None and (top >= .88 or (top < .05 and not heading)
                                       or x + cx <= .08 * width or x > .92 * width)
        extra = False
        if is_shape and not (metadata or caption):
            if role is None:
                if originals is not None and slide.id in originals:
                    extra = originals[slide.id].get(sid) != (bounds(sh), full_text)
                else:
                    extra = at_edge or (has_body and bool(box))
            elif role in {"ftr", "sldNum"} or (role in {"body", "obj"} and top is not None and top >= .88):
                extra = True

        if is_shape:
            fill = sh.find(f"{q(P, 'spPr')}/{q(A, 'solidFill')}")
            blocks = [(sh.find(q(P, "txBody")), rgb(fill, palette) or (None if banner else bg))]
        else:
            blocks = [(cell.find(q(A, "txBody")),
                       rgb(cell.find(f"{q(A, 'tcPr')}/{q(A, 'solidFill')}"), palette) or bg)
                      for cell in sh.iter(q(A, "tc"))]
        index = 0
        seen = set()
        for body, backdrop in blocks:
            if body is None:
                continue
            for para in body.findall(q(A, "p")):
                index += 1
                text = paragraph_text(para)
                value = normalize(text)
                if not value:
                    continue
                flags = set(text_flags(body, para, backdrop, palette, metadata or caption))
                if (slide.number, sid, value) not in allowed:
                    flags.update(copy_flags(text))
                    if extra:
                        flags.add("unapproved text box")
                    if is_shape and len(value) >= 16 and value in seen:
                        flags.add("repeated recap")
                seen.add(value)
                if flags:
                    yield (f"slide {slide.number}, {name} (id {sid}), paragraph {index}: "
                           f"{', '.join(sorted(flags))}: {value[:120]}")
