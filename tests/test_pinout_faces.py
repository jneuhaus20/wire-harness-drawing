"""Pinout diagrams are the maker's own face drawing, to scale, with each contact where that drawing puts it, by its real number.

The reference is each maker's drawing, as transcribed here with its citation. Each example's face
drawing (examples/*/faces/*.svg) is copied from that drawing's linework, and its source states each
contact where the drawing does. The XLR is the hard case: its contacts are numbered out of order
round the face and are not evenly spaced.
"""
import json
import math
import re
import tempfile
import unittest
from pathlib import Path

import yaml

from tests.generator import repository, run_generator

# (example, connector, face drawing, contact positions in mm on the mating face, y down, as the maker's drawing gives them)
faces = [
    # Neutrik ST-NC3FXX (nc3fxx-2.dxf), front view: contact bores at x ±4.05 and (0, 3.95) below the axis, 1 at the right
    ("xlr-mic-cable", "P1", "NC3FXX.svg", {"1": (4.05, 0), "2": (-4.05, 0), "3": (0, 3.95)}),
    # NC3MXX: the female's insert mirrored left to right, so 1 and 2 trade places (owner's statement)
    ("xlr-mic-cable", "P2", "NC3MXX.svg", {"1": (-4.05, 0), "2": (4.05, 0), "3": (0, 3.95)}),
    # TE C-5-747904-2 rev V, front view: 2.77 pitch, rows 2.84 apart, "1" printed top left and "9" bottom right
    ("sensor-branch", "P1", "5-747904-2.svg", {"1": (-5.54, -1.42), "2": (-2.77, -1.42), "3": (0, -1.42), "4": (2.77, -1.42),
                                               "5": (5.54, -1.42), "6": (-4.115, 1.42), "7": (-1.345, 1.42), "8": (1.42, 1.42),
                                               "9": (4.19, 1.42)}),
    # Molex 26950000-SD, 2695 front view shortened to 4 circuits by its DIM A table: 2.54 pitch, circuit 1 at the left
    ("sensor-branch", "J1", "22-01-3047.svg", {"1": (-3.81, 0), "2": (-1.27, 0), "3": (1.27, 0), "4": (3.81, 0)}),
    ("sensor-branch", "J3", "22-01-3057.svg", {"1": (-5.08, 0), "2": (-2.54, 0), "3": (0, 0), "4": (2.54, 0), "5": (5.08, 0)}),
    # Molex SD-70107-0001-0024: 2.54 pitch, lengthened to 16 circuits; circuit 1 at the right per its triangle marks
    ("taz6-y-z", "P1", "70107-0015.svg", {str(n): (19.05 - (n - 1) * 2.54, 0) for n in range(1, 17)}),
    # JST PH catalogue ePH.pdf: 2.0 pitch; no face-on view, so the outline is traced from the owner's photo; circuit 1 at the right
    ("taz6-y-z", "J1", "PHR-6.svg", {"1": (5, 0), "2": (3, 0), "3": (1, 0), "4": (-1, 0), "5": (-3, 0), "6": (-5, 0)}),
]


def is_scaled_copy(drawn: dict[str, tuple[float, float]], real: dict[str, tuple[float, float]], scale: float) -> bool:
    """Whether the drawn positions are the real ones at exactly this scale and moved, never turned or mirrored."""
    if set(drawn) != set(real):
        return False
    first = sorted(real)[0]
    offset = (drawn[first][0] - scale * real[first][0], drawn[first][1] - scale * real[first][1])
    return all(math.dist(drawn[pin], (offset[0] + scale * x, offset[1] + scale * y)) < 0.02 * scale for pin, (x, y) in real.items())


class PinoutFaceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.directory = tempfile.TemporaryDirectory()
        cls.outputs = {}
        for example in {example for example, *_ in faces}:
            output = Path(cls.directory.name) / example
            run_generator(repository / "examples" / example / f"{example}.yaml", output, "--no-wireviz")
            cls.outputs[example] = output

    @classmethod
    def tearDownClass(cls) -> None:
        cls.directory.cleanup()

    def test_the_reference_xlr_is_out_of_order_and_uneven(self) -> None:
        contacts = faces[0][3]
        self.assertNotEqual(sorted(contacts, key=lambda pin: math.atan2(contacts[pin][1], contacts[pin][0])), ["1", "2", "3"])
        sides = sorted(round(math.dist(contacts[a], contacts[b]), 2) for a, b in (("1", "2"), ("2", "3"), ("1", "3")))
        self.assertGreater(sides[-1] - sides[0], 1)

    def test_each_source_states_its_contacts_where_the_makers_drawing_puts_them_and_cites_it(self) -> None:
        for example, designator, drawing, contacts in faces:
            with self.subTest(f"{example} {designator}"):
                source = yaml.safe_load((repository / "examples" / example / f"{example}.yaml").read_text())
                face = source["connectors"][designator]["face"]
                self.assertEqual(face["view"], "mating face")
                self.assertEqual(face["drawing"], f"faces/{drawing}")
                self.assertTrue(face["source"].strip())
                stated = {str(pin): tuple(position) for pin, position in face["cavities"].items()}
                self.assertTrue(is_scaled_copy(stated, contacts, 1), stated)

    def test_each_face_drawing_is_in_mm_and_names_the_makers_drawing(self) -> None:
        for example, designator, drawing, _ in faces:
            with self.subTest(f"{example} {designator}"):
                svg = (repository / "examples" / example / "faces" / drawing).read_text()
                self.assertIn('data-units="mm"', svg)
                self.assertRegex(svg, r'data-source="[^"]*(Neutrik|TE|Molex|JST)[^"]*"')

    def test_the_drawings_pinout_draws_the_face_to_scale_with_each_numbered_contact_where_the_drawing_puts_it(self) -> None:
        for example, designator, drawing, contacts in faces:
            with self.subTest(f"{example} {designator}"):
                sheets = "".join(path.read_text() for path in sorted(self.outputs[example].glob("*.sheet*.svg")))
                group = re.search(rf'<g class="pinout" data-connector="{designator}" data-scale="([\d.]+)">(.*?</g>.*?)</g>', sheets, re.S)
                self.assertIsNotNone(group)
                scale, body = float(group[1]), group[2]
                self.assertRegex(body, rf'<g class="face" [^>]*scale\({scale:.4f}\)')
                circles = re.findall(r'<circle cx="([-\d.]+)" cy="([-\d.]+)"', body)
                labels = re.findall(r'<text[^>]*>([^<]+)</text>', body)[1:]
                drawn = {label: (float(x), float(y)) for label, (x, y) in zip(labels, circles)}
                self.assertTrue(is_scaled_copy(drawn, contacts, scale), drawn)
                self.assertIn("MATING FACE", body)

    def test_the_explorer_model_carries_the_same_face_in_mm(self) -> None:
        for example, designator, drawing, contacts in faces:
            with self.subTest(f"{example} {designator}"):
                model = json.loads((self.outputs[example] / f"{example}.harness.json").read_text())
                connector = next(item for item in model["connectors"] if item["id"] == designator)
                drawn = {pin: tuple(position) for pin, position in connector["face"]["cavities"].items()}
                self.assertTrue(is_scaled_copy(drawn, contacts, 1), drawn)
                self.assertEqual(connector["face"]["view"], "mating face")
                self.assertTrue(connector["face"]["paths"])
                self.assertEqual(len(connector["face"]["viewBox"]), 4)


if __name__ == "__main__":
    unittest.main()
