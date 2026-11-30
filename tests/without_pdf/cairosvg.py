"""Stands in for cairosvg when the tests run the generator, so it skips the PDF.

Writing the PDF is most of a small run's time (about 0.55 s of 0.7 s, nearly all of it importing and
running cairosvg), and almost no test reads it. The generator already treats a missing cairosvg as
"no PDF", so this needs no change to it. tests/test_examples.py runs every example with the real
cairosvg and checks each PDF.
"""
raise ImportError("cairosvg withheld by the tests")
