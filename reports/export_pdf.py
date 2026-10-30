"""Export the canonical DOCX through LibreOffice without changing its styles.

Requires the original Times New Roman regular/bold/italic/bold-italic fonts.
No font substitution is accepted in the published PDF. --preview is explicitly
for local review when the machine cannot supply the document's original fonts.
"""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Bao_cao_BTL_ExtensionDetector.docx"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outdir", type=Path, default=ROOT)
    parser.add_argument("--preview", action="store_true", help="Allow local font substitution; produces a clearly named preview only")
    args = parser.parse_args()
    for command in ["soffice", "fc-match", "pdffonts"]:
        if not shutil.which(command):
            parser.error(f"Missing {command}; install LibreOffice, Fontconfig and Poppler")
    missing = []
    for style in ["Regular", "Bold", "Italic", "Bold Italic"]:
        match = subprocess.check_output(["fc-match", "-f", "%{family}|%{weight}|%{slant}", f"Times New Roman:style={style}"], text=True)
        family, weight, slant = match.split("|")
        # Fontconfig can return the regular face even when another requested
        # style is absent. Check the selected weight/slant as well as family.
        bold = int(weight.split(",")[0]) >= 180
        italic = int(slant.split(",")[0]) >= 100
        if ("Times New Roman" not in family.split(",")
                or bold != ("Bold" in style) or italic != ("Italic" in style)):
            missing.append(style)
    if missing and not args.preview:
        parser.error("Original Times New Roman fonts unavailable: " + ", ".join(missing) + ". Install licensed fonts, then retry. DOCX styles remain unchanged. Use --preview --outdir /tmp/report-preview for local layout review only.")
    if args.preview and args.outdir.resolve() == ROOT:
        parser.error("Preview files must be exported outside the repository root")
    args.outdir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="extensiondetector-pdf-") as tmp:
        profile = Path(tmp) / "profile"
        env = os.environ.copy()
        env["XDG_CACHE_HOME"] = str(Path(tmp) / "cache")
        subprocess.run(["soffice", f"-env:UserInstallation={profile.as_uri()}", "--headless", "--convert-to",
                        "pdf:writer_pdf_Export:{\"UseTaggedPDF\":{\"type\":\"boolean\",\"value\":\"true\"}}",
                        "--outdir", tmp, str(SOURCE)], check=True, env=env, timeout=120)
        pdf = Path(tmp) / SOURCE.with_suffix(".pdf").name
        if not pdf.is_file() or pdf.stat().st_size == 0:
            raise RuntimeError("LibreOffice did not produce a PDF")
        fonts = subprocess.check_output(["pdffonts", str(pdf)], text=True)
        # TimesNewRomanPS*, plus the existing symbol font used for list bullets.
        unexpected = [line.split()[0] for line in fonts.splitlines()[2:]
                      if line.strip() and not any(name in line.split()[0] for name in ["TimesNewRoman", "Times-New-Roman", "OpenSymbol", "Symbol"])]
        if unexpected and not args.preview:
            raise RuntimeError("Font substitution detected; PDF not published: " + ", ".join(unexpected))
        suffix = ".preview.pdf" if args.preview else ".pdf"
        output = args.outdir / (SOURCE.stem + suffix)
        shutil.copyfile(pdf, output)
        print(output)
        if args.preview:
            print("PREVIEW ONLY: fonts may be substituted; not the final font-preserving PDF.")


if __name__ == "__main__":
    main()
