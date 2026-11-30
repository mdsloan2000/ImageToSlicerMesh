"""
CLI: Prepare an SVG (or all SVGs in a directory) for Plasticity import.

Usage:
    python scripts/prepare_svg.py output/svg/bell_pepper.svg
    python scripts/prepare_svg.py output/svg/
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from pipeline.stage2_svg_to_plasticity import prepare_for_plasticity


def main():
    parser = argparse.ArgumentParser(
        description="Stage 2: Validate and flatten SVGs for Plasticity import."
    )
    parser.add_argument("input", help="SVG file or directory of SVGs")
    parser.add_argument("--output", "-o", default=None,
                        help="Output directory (default: output/plasticity/)")
    args = parser.parse_args()

    input_path = Path(args.input)
    out_dir = Path(args.output) if args.output else Path(__file__).parent.parent / "output" / "plasticity"

    if input_path.is_dir():
        svgs = sorted(input_path.glob("*.svg"))
        if not svgs:
            print(f"No SVG files found in {input_path}")
            sys.exit(1)
        print(f"Processing {len(svgs)} SVGs from {input_path}")
        results = []
        for svg in svgs:
            r = prepare_for_plasticity(svg, out_dir)
            results.append((svg.name, r))

        print("\n--- Summary ---")
        for name, r in results:
            status = f"✓ {r.name}" if r else "✗ failed"
            print(f"  {name} → {status}")

    elif input_path.is_file():
        result = prepare_for_plasticity(input_path, out_dir)
        if result:
            print(f"\n✓ Done: {result}")
        else:
            print("\n✗ Failed.")
            sys.exit(1)
    else:
        print(f"Input not found: {input_path}")
        sys.exit(1)


if __name__ == "__main__":
    main()
