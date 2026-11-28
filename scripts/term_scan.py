"""Find the spelling of terms in PPTX, POTX, DOCX, Markdown and text."""
import argparse
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

from deck_package import A, Deck, paragraph_text, q

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
STRICT_W = "http://purl.oclc.org/ooxml/wordprocessingml/main"


def pptx_texts(path):
    with Deck(path) as deck:
        for slide in deck.slides():
            for paragraph in deck.xml(slide.part).iter(q(A, "p")):
                text = paragraph_text(paragraph)
                if text.strip():
                    yield f"slide{slide.number}", text
            for text in deck.notes_body(slide.notes):
                if text.strip():
                    yield f"notesSlide{slide.number}", text


def docx_texts(path):
    with ZipFile(path) as doc:
        xml = ET.fromstring(doc.read("word/document.xml"))
        paragraph_tags = {q(namespace, "p") for namespace in (W, STRICT_W)}
        text_tags = {q(namespace, "t") for namespace in (W, STRICT_W)}
        paragraphs = (element for element in xml.iter() if element.tag in paragraph_tags)
        for number, paragraph in enumerate(paragraphs, 1):
            text = "".join(element.text or "" for element in paragraph.iter()
                           if element.tag in text_tags)
            if text.strip():
                yield f"para{number}", text


def plain_texts(path):
    for number, line in enumerate(path.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1):
        yield f"line{number}", line


READERS = {".pptx": pptx_texts, ".potx": pptx_texts,
           ".docx": docx_texts, ".md": plain_texts, ".txt": plain_texts}


def files(paths):
    for item in paths:
        path = Path(item)
        candidates = sorted(path.rglob("*")) if path.is_dir() else [path]
        for candidate in candidates:
            if candidate.suffix.lower() in READERS and not candidate.name.startswith("~$"):
                yield candidate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--terms", nargs="+", required=True)
    parser.add_argument("--paths", nargs="+", required=True)
    parser.add_argument("--width", type=int, default=60)
    args = parser.parse_args()
    if args.width < 0 or any(not term for term in args.terms):
        parser.error("use nonempty terms and a nonnegative context width")
    sys.stdout.reconfigure(encoding="utf-8")
    pattern = re.compile("|".join(re.escape(term) for term in args.terms), re.IGNORECASE)
    for path in files(args.paths):
        try:
            for where, text in READERS[path.suffix.lower()](path):
                for match in pattern.finditer(text):
                    start = max(0, match.start() - args.width)
                    context = text[start:match.end() + args.width].strip().replace("\n", " ")
                    print(f"{path.name} | {where} | {match.group(0)} | {context}")
        except (BadZipFile, ET.ParseError, KeyError, OSError, ValueError) as error:
            print(f"{path} | skipped | {error}", file=sys.stderr)


if __name__ == "__main__":
    main()
