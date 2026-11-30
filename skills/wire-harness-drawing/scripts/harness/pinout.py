"""A connector's pinout diagram, drawn to scale from the maker's face drawing the source cites."""
import math
from dataclasses import dataclass

from harness.source import chosen_color, HarnessSource, cavity_positions, color_parts, display_color, wire_end
from harness.svg import ink, text

title_height = 20
margin = 8
largest_face = (340, 200)   # the face drawing is scaled evenly to fit within this, in px
largest_scale = 14          # px per mm, so a small face is not blown up past legibility
smallest_mark = 5           # px: a cavity mark is never drawn smaller than this radius


# A block drawn at a position the table flow chooses.
@dataclass
class Figure:
    width: float
    height: float
    svg_at: object  # (x, y) -> str

    def draw(self, x: float, y: float) -> str:
        return self.svg_at(x, y)


def is_dark(color: str) -> bool:
    red, green, blue = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return 0.299 * red + 0.587 * green + 0.114 * blue < 140


def cavity_diameter(face: dict, positions: dict[str, tuple[float, float]]) -> float:
    """The cavity diameter in mm: as the face states it, else 0.6 of the closest two cavities' spacing."""
    if face.get("cavity"):
        return float(face["cavity"])
    points = list(positions.values())
    if len(points) < 2:
        return face["_drawing"]["viewBox"][2] * 0.1
    return 0.6 * min(math.dist(a, b) for i, a in enumerate(points) for b in points[i + 1:])


def face_scale(view_box: list[float]) -> float:
    """px per mm at which a face drawing is drawn: even in x and y, so it is to scale."""
    return min(largest_face[0] / view_box[2], largest_face[1] / view_box[3], largest_scale)


# The face is the maker's linework, scaled evenly; each cavity is filled with the colour of the
# wire in it (its base colour), empty cavities are white, and each carries its pin name.
def pinout_figure(source: HarnessSource, designator: str, connector: dict) -> Figure | None:
    """The pinout diagram of a connector with a stated face, or None."""
    face = connector.get("face") or {}
    positions = cavity_positions(connector)
    if not positions or not face.get("_drawing"):
        return None
    wire_colors = {}
    for wire in source["wires"]:
        for end in ("from", "to"):
            end_designator, pin = wire_end(wire[end])
            if end_designator == designator and pin not in wire_colors and chosen_color(wire):
                wire_colors[pin] = display_color(color_parts(chosen_color(wire))[0])
    view_box, paths = face["_drawing"]["viewBox"], face["_drawing"]["paths"]
    scale = face_scale(view_box)
    face_width, face_height = view_box[2] * scale, view_box[3] * scale
    mark = max(cavity_diameter(face, positions) * scale / 2, smallest_mark)
    title = f"{designator} PINOUT, {face.get('view', 'mating face').upper()}"
    width = max(face_width + 2 * margin, len(title) * 6.5)
    height = title_height + face_height + 2 * margin

    def svg_at(x: float, y: float) -> str:
        left = x + (width - face_width) / 2
        top = y + title_height + margin
        place = lambda mx, my: (left + (mx - view_box[0]) * scale, top + (my - view_box[1]) * scale)  # noqa: E731
        out = [f'<g class="pinout" data-connector="{designator}" data-scale="{scale:.4f}">',
               text(x + width / 2, y + 12, title, 10.5, "middle", "bold"),
               f'<g class="face" transform="translate({left - view_box[0] * scale:.2f} {top - view_box[1] * scale:.2f}) scale({scale:.4f})" '
               f'fill="none" stroke="{ink}" stroke-width="{0.7 / scale:.4f}" stroke-linejoin="round">'
               + "".join(f'<path d="{d}"/>' for d in paths) + "</g>"]
        for pin, (mx, my) in positions.items():
            cx, cy = place(mx, my)
            fill = wire_colors.get(pin, "white")
            label_color = "white" if fill != "white" and is_dark(fill) else ink
            out.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{mark:.2f}" fill="{fill}" stroke="{ink}" stroke-width="0.8"/>')
            out.append(text(cx, cy + min(mark, 8) * 0.38, pin, min(8, mark * 1.1), "middle", "bold", fill=label_color))
        out.append("</g>")
        return "".join(out)

    return Figure(width, height, svg_at)
