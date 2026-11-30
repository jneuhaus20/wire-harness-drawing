"""Connectors not yet chosen draw as generic parts, and a stated cavity layout draws as a pinout."""
import re
import tempfile
import unittest
from pathlib import Path

from tests.generator import run_generator_on_text, example_text
from tests.test_output_integrity import generate, two_wire_harness

from harness.source import cavity_positions, display_colors  # noqa: E402  (tests.generator puts scripts/ on the path)

generic_harness = example_text("unknowns")


class GenericConnectorTest(unittest.TestCase):
    def test_a_connector_without_a_part_number_is_reported_as_generic(self) -> None:
        self.assertIn("WARN   P1: no part number; drawn as a generic connector", generate(self, generic_harness).read("checks.txt"))

    def test_the_bom_names_it_as_a_generic_part(self) -> None:
        row = generate(self, generic_harness).bom_rows()[0]
        self.assertEqual((row["pn"], row["description"]), ("TBD", "Generic 2-position connector, circular, male"))

    def test_sheet_one_draws_it_as_generic_in_its_shape_and_gender(self) -> None:
        sheet = generate(self, generic_harness).sheets()[0]
        self.assertEqual(len(re.findall(r'class="connector-body generic circular"', sheet)), 1)
        self.assertEqual(len(re.findall(r'class="connector-body rectangular"', sheet)), 2)
        self.assertEqual(sheet.count('class="mating-male"'), 1)
        self.assertEqual(sheet.count('class="mating-female"'), 2)
        self.assertIn(">GENERIC 2-PIN<", sheet)

    def test_a_chosen_connector_is_not_called_generic(self) -> None:
        self.assertNotIn("generic", generate(self, two_wire_harness.replace("pincount: 2,", "pincount: 2, pn: X1,")).sheets()[0])


class CavityLayoutTest(unittest.TestCase):
    def test_cavities_are_used_as_given_in_mm(self) -> None:
        positions = cavity_positions({"pins": ["A", "B"], "face": {"cavities": {"A": [0, 0], "B": [3.5, 1]}}})
        self.assertEqual(positions, {"A": (0, 0), "B": (3.5, 1)})

    def test_no_stated_face_means_no_positions(self) -> None:
        self.assertEqual(cavity_positions({"pincount": 4}), {})


class PinoutDiagramTest(unittest.TestCase):
    def test_a_connector_with_a_stated_face_gets_a_pinout_diagram(self) -> None:
        tables = generate(self, generic_harness).sheets()[1]
        diagram = re.search(r'<g class="pinout" data-connector="J1"[^>]*>(.*?</g>.*?)</g>', tables, re.S)
        self.assertIsNotNone(diagram)
        self.assertEqual(diagram.group(1).count("<circle"), 4)
        self.assertIn('<g class="face"', diagram.group(1), "the maker's face drawing is drawn")
        self.assertIn(f'fill="{display_colors["BK"]}"', diagram.group(1), "pin 1 carries the BK wire")
        self.assertIn(">J1 PINOUT, MATING FACE<", tables)

    def test_a_connector_without_one_gets_no_diagram(self) -> None:
        self.assertNotIn('data-connector="P1"', generate(self, generic_harness).sheets()[1])


class ConnectorValueTest(unittest.TestCase):
    def findings_for(self, replacement: tuple[str, str]) -> str:
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        process = run_generator_on_text(generic_harness.replace(*replacement), directory, "--check-only")
        self.assertNotIn("Traceback", process.stderr, process.stderr)
        return (directory / "harness.checks.txt").read_text()

    def test_shape_and_gender_take_known_words(self) -> None:
        findings = self.findings_for(("shape: circular, gender: male", "shape: oval, gender: both"))
        self.assertIn("ERROR  P1: shape 'oval' is not rectangular or circular", findings)
        self.assertIn("ERROR  P1: gender 'both' is not male or female", findings)

    def test_a_made_up_grid_or_ring_is_refused(self) -> None:
        findings = self.findings_for(("cavities: {1: [-3.81, 0], 2: [-1.27, 0], 3: [1.27, 0], 4: [3.81, 0]}}", "grid: [1, 4], ring: true}"))
        self.assertIn("ERROR  J1: face grid is not accepted: copy the face from the maker's drawing", findings)
        self.assertIn("ERROR  J1: face ring is not accepted", findings)

    def test_a_face_cites_its_source_and_its_drawing(self) -> None:
        findings = self.findings_for(('source: "Molex sales drawing 26950000-SD, 2695 front (mating) view", drawing: faces/22-01-3047.svg,', ""))
        self.assertIn("ERROR  J1: face source must name the maker's drawing the face is copied from", findings)
        self.assertIn("ERROR  J1: face drawing must be the SVG copied from the maker's drawing", findings)

    def test_a_face_drawing_must_exist(self) -> None:
        self.assertIn("ERROR  J1: face drawing missing.svg not found",
                      self.findings_for(("drawing: faces/22-01-3047.svg", "drawing: faces/missing.svg")))

    def test_cavities_must_place_every_pin_inside_the_drawing(self) -> None:
        findings = self.findings_for(("cavities: {1: [-3.81, 0], 2: [-1.27, 0], 3: [1.27, 0], 4: [3.81, 0]}", "cavities: {1: [-3.81, 0], 2: [40, 0]}"))
        self.assertIn("ERROR  J1: face cavities do not place pins 3, 4", findings)
        self.assertIn("ERROR  J1: face cavities 2 lie outside face drawing faces/22-01-3047.svg", findings)

    def test_a_face_names_a_known_view(self) -> None:
        findings = self.findings_for(("view: mating face, source:", "view: side, source:"))
        self.assertIn("ERROR  J1: face view 'side' is not mating face or rear", findings)


if __name__ == "__main__":
    unittest.main()
