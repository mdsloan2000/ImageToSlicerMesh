"""
Stage 2: SVG → Plasticity Import Prep

Prepares a traced SVG for clean import into Plasticity 4.x:
  1. Validate all paths are closed (end with Z/z) — open paths won't extrude
  2. Flatten transforms to absolute coordinates via Inkscape CLI
  3. Write a *_plasticity.svg copy to output/plasticity/

Plasticity import: File → Import → SVG
Save checkpoint immediately after import:
    File → Save As → <name>_baseline.plasticity

Status: Implemented — validate + flatten via Inkscape; manual Plasticity import.
"""

import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SVG_NS = "http://www.w3.org/2000/svg"

INKSCAPE_PATHS = [
    r"C:\Program Files\Inkscape\bin\inkscape.exe",
    "inkscape",
]


def _inkscape_exe() -> str | None:
    for candidate in INKSCAPE_PATHS:
        if shutil.which(candidate) or Path(candidate).exists():
            return candidate
    return None


def validate_closed_paths(svg_path: Path) -> list[str]:
    """
    Parse the SVG and return a list of warning strings for any open paths.
    A path is considered open if its 'd' attribute does not end with Z or z.
    Open paths won't extrude cleanly in Plasticity.
    """
    warnings = []
    try:
        tree = ET.parse(svg_path)
    except ET.ParseError as e:
        return [f"Could not parse SVG: {e}"]

    root = tree.getroot()
    # Handle SVGs with and without namespace prefix
    paths = root.findall(f".//{{{SVG_NS}}}path") or root.findall(".//path")

    if not paths:
        warnings.append("No <path> elements found in SVG.")
        return warnings

    for i, elem in enumerate(paths):
        d = (elem.get("d") or "").strip()
        if not d:
            warnings.append(f"Path #{i}: empty 'd' attribute.")
            continue
        if not d.upper().endswith("Z"):
            # Trim to last token for a readable snippet
            snippet = d[-30:].replace("\n", " ")
            warnings.append(f"Path #{i}: appears open (ends with '...{snippet}').")

    return warnings


def flatten_transforms(svg_path: Path, out_path: Path) -> Path | None:
    """
    Use Inkscape CLI to flatten all transforms to absolute coordinates and
    write a plain SVG to out_path. Required before Plasticity import to avoid
    misaligned geometry.

    Returns out_path on success, None on failure.
    """
    exe = _inkscape_exe()
    if not exe:
        print("  [!] Inkscape not found — cannot flatten transforms.")
        return None

    # Inkscape 1.x: export as plain SVG with transforms baked in
    cmd = [
        exe,
        str(svg_path),
        "--actions=select-all;object-flatten-transforms;",
        "--export-type=svg",
        "--export-plain-svg",
        f"--export-filename={out_path}",
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if result.returncode == 0 and out_path.exists():
        print(f"  [✓] Transforms flattened → {out_path.name}")
        return out_path
    # Inkscape sometimes exits 0 but writes nothing; fall back to a straight copy
    print(f"  [!] Inkscape flatten failed (rc={result.returncode}) — using file copy.")
    shutil.copy2(svg_path, out_path)
    return out_path


def prepare_for_plasticity(svg_path: str | Path,
                            output_dir: str | Path = None) -> Path | None:
    """
    Main entry point for Stage 2.

    1. Validates closed paths and prints any warnings.
    2. Flattens transforms via Inkscape CLI (falls back to copy if unavailable).
    3. Writes <stem>_plasticity.svg to output_dir.

    Returns the output path, or None if the input SVG does not exist.
    """
    svg_path = Path(svg_path)
    if not svg_path.exists():
        print(f"  [✗] Input not found: {svg_path}")
        return None

    if output_dir is None:
        output_dir = svg_path.parent.parent / "plasticity"
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"\nPreparing: {svg_path.name}")

    # Step 1: validate
    warnings = validate_closed_paths(svg_path)
    if warnings:
        for w in warnings:
            print(f"  [!] {w}")
    else:
        print(f"  [✓] All paths closed ({svg_path.name})")

    # Step 2: flatten transforms
    out_path = output_dir / f"{svg_path.stem}_plasticity.svg"
    result = flatten_transforms(svg_path, out_path)
    if result is None:
        # Inkscape unavailable — plain copy is still usable for most vtracer output
        shutil.copy2(svg_path, out_path)
        print(f"  [~] Copied as-is (no transform flattener available) → {out_path.name}")
        return out_path

    return out_path
