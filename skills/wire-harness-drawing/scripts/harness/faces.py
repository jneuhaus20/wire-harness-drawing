"""A connector face as its maker draws it: the drawing's linework, read from an SVG in mm.

A face drawing is copied from the maker's own drawing (its DXF, or its PDF linework scaled by
the drawing's scale), never drawn from memory or from a footprint. It is an SVG whose viewBox
is in mm with y down, that says data-units="mm" and names its source in data-source, and whose
<path> elements are the face's outline, keying and cavities.
"""
import re
import xml.etree.ElementTree as ElementTree
from pathlib import Path

svg_namespace = "{http://www.w3.org/2000/svg}"


def read_face_drawing(path: Path) -> tuple[dict | None, str | None]:
    """A face drawing's viewBox [x, y, width, height] and path data; or None and why not."""
    if not path.is_file():
        return None, f"face drawing {path.name} not found"
    try:
        root = ElementTree.parse(path).getroot()
    except ElementTree.ParseError as error:
        return None, f"face drawing {path.name} is not an SVG: {error}"
    if root.tag not in ("svg", f"{svg_namespace}svg"):
        return None, f"face drawing {path.name} is not an SVG"
    if root.get("data-units") != "mm":
        return None, f'face drawing {path.name} does not say data-units="mm"'
    if not (root.get("data-source") or "").strip():
        return None, f"face drawing {path.name} does not name the maker's drawing it was copied from in data-source"
    numbers = [float(n) for n in re.findall(r"-?[\d.]+(?:e-?\d+)?", root.get("viewBox") or "")]
    if len(numbers) != 4 or numbers[2] <= 0 or numbers[3] <= 0:
        return None, f"face drawing {path.name} has no viewBox in mm"
    paths = [element.get("d") for element in root.iter() if element.tag in ("path", f"{svg_namespace}path") and element.get("d")]
    if not paths:
        return None, f"face drawing {path.name} has no linework"
    return {"viewBox": numbers, "paths": paths, "source": root.get("data-source").strip()}, None


if __name__ == "__main__":
    raise SystemExit("This module is part of harnessgen.py.")
