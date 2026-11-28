"""Render selected slides, preserving their aspect ratio.

Requires PowerPoint + pywin32 on Windows, or LibreOffice + Poppler (pdftoppm).
Pillow is used to cap the image dimensions. The output folder also holds temp files.
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from deck_package import Deck


def find_soffice():
    options = [shutil.which("soffice"), shutil.which("libreoffice"),
               "/Applications/LibreOffice.app/Contents/MacOS/soffice"]
    for var in ("ProgramFiles", "ProgramFiles(x86)"):
        if os.environ.get(var):
            options.append(str(Path(os.environ[var]) / "LibreOffice/program/soffice.exe"))
    return next((path for path in options if path and Path(path).is_file()), None)


def export_powerpoint(source, outputs, max_side, size, scratch):
    import win32com.client

    copy = scratch / ("render_input" + source.suffix.lower())
    shutil.copy2(source, copy)
    # Leave the app running if COM connected to a user's existing instance.
    app = win32com.client.DispatchEx("PowerPoint.Application")
    presentation = app.Presentations.Open(str(copy), True, False, False)
    try:
        width, height = size or (presentation.PageSetup.SlideWidth, presentation.PageSetup.SlideHeight)
        scale = max_side / max(width, height)
        pixels = max(1, round(width * scale)), max(1, round(height * scale))
        for number, output in outputs.items():
            presentation.Slides(number).Export(str(output), "PNG", *pixels)
    finally:
        presentation.Close()


def export_libreoffice(source, outputs, max_side, scratch):
    soffice, poppler = find_soffice(), shutil.which("pdftoppm")
    if not (soffice and poppler):
        raise RuntimeError("LibreOffice (soffice) and Poppler (pdftoppm) are required")
    pdf = scratch / (source.stem + ".pdf")
    command = [soffice, "-env:UserInstallation=" + (scratch / "lo_profile").as_uri(),
               "--headless", "--convert-to", "pdf:impress_pdf_Export:{\"ExportHiddenSlides\":{\"type\":\"boolean\",\"value\":\"true\"}}",
               "--outdir", str(scratch), str(source)]
    environment = {**os.environ, **dict.fromkeys(("TMP", "TEMP", "TMPDIR"), str(scratch))}
    result = subprocess.run(command, check=True, capture_output=True, text=True, errors="replace",
                            timeout=120, cwd=scratch, env=environment)
    if not pdf.is_file():
        raise RuntimeError(f"LibreOffice did not produce a PDF. {result.stdout.strip()} {result.stderr.strip()}")
    for number, output in outputs.items():
        subprocess.run(
            [poppler, "-png", "-f", str(number), "-l", str(number),
             "-r", "144", "-scale-to", str(max_side), "-singlefile", str(pdf), str(output.with_suffix(""))],
            check=True, timeout=60, cwd=scratch, env=environment)
        if not output.is_file():
            raise RuntimeError(f"PDF export has no slide {number}")


def select_backends(choice):
    if choice != "auto":
        return [choice]
    return ["powerpoint", "libreoffice"] if os.name == "nt" else ["libreoffice"]


def render(source, destination, slides=None, prefix="p", max_side=2400, backend="auto"):
    source, destination = Path(source).resolve(strict=True), Path(destination).resolve()
    if not prefix or Path(prefix).name != prefix or any(char in prefix for char in '<>:"/\\|?*'):
        raise ValueError("prefix must be a filename prefix, without directory separators")
    if max_side < 1:
        raise ValueError("max side must be positive")
    with Deck(source) as deck:
        count = len(list(deck.slides()))
        size = deck.size()
    numbers = list(dict.fromkeys(slides if slides is not None else range(1, count + 1)))
    if not numbers or any(not 1 <= number <= count for number in numbers):
        raise ValueError(f"select slide numbers in 1–{count}")
    destination.mkdir(parents=True, exist_ok=True)
    failures = []
    for engine in select_backends(backend):
        with TemporaryDirectory(dir=destination) as directory:
            scratch = Path(directory)
            outputs = {number: scratch / f"{prefix}{number:02d}.png" for number in numbers}
            try:
                if engine == "powerpoint":
                    export_powerpoint(source, outputs, max_side, size, scratch)
                else:
                    export_libreoffice(source, outputs, max_side, scratch)
                for output in outputs.values():
                    with Image.open(output) as image:
                        image.load()
                        if max(image.size) > max_side:
                            image.thumbnail((max_side, max_side))
                            # Avoid writing while the input handle is open on Windows.
                            scaled = output.with_name("scaled_" + output.name)
                            image.save(scaled)
                        else:
                            scaled = None
                    if scaled:
                        scaled.replace(output)
            except Exception as error:
                failures.append(f"{engine}: {error}")
                continue
            return engine, [output.replace(destination / output.name) for output in outputs.values()]
    raise RuntimeError("rendering failed: " + "; ".join(failures))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deck")
    parser.add_argument("out_dir")
    parser.add_argument("--prefix", default="p")
    parser.add_argument("--slides", nargs="+", type=int)
    parser.add_argument("--max", type=int, default=2400, help="longest side in pixels")
    parser.add_argument("--backend", choices=("auto", "powerpoint", "libreoffice"), default="auto")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        backend, outputs = render(args.deck, args.out_dir, args.slides, args.prefix, args.max, args.backend)
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(1, f"{error}\n")
    print(f"Renderer: {backend}", file=sys.stderr)
    for output in outputs:
        print(output)


if __name__ == "__main__":
    main()
