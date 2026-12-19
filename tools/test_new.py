"""Regression tests for copying self-contained templates.

Run with: python -m unittest discover -s tools -p 'test_*.py'
"""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import new


class NewTemplateTests(unittest.TestCase):
    def test_copy_keeps_pdf_figures_and_excludes_build_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            templates = root / "templates"
            source = templates / "report"
            figures = source / "figures"
            figures.mkdir(parents=True)
            files = {
                "main.tex": "example report",
                "utmreport.cls": "example class",
                "utm-logo.jpeg": "example logo",
                "figures/diagram.pdf": "example figure",
                "main.pdf": "compiled report",
                "main.aux": "auxiliary output",
                "main.log": "build log",
                "main.out": "outline output",
                "main.toc": "contents output",
                "main.synctex.gz": "synchronization output",
            }
            for name, content in files.items():
                (source / name).write_text(content, encoding="utf-8")
            target = root / "report"

            with patch.object(new, "TEMPLATES", templates), contextlib.redirect_stdout(io.StringIO()):
                result = new.main(["report", str(target)])

            self.assertEqual(result, 0)
            copied = {str(path.relative_to(target)) for path in target.rglob("*") if path.is_file()}
            self.assertEqual(copied, {"main.tex", "utmreport.cls", "utm-logo.jpeg", "figures/diagram.pdf"})
            for name in copied:
                self.assertEqual((target / name).read_bytes(), (source / name).read_bytes())

    def test_nonempty_destination_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "report"
            target.mkdir()
            original = target / "main.tex"
            original.write_text("existing work", encoding="utf-8")

            with contextlib.redirect_stdout(io.StringIO()):
                result = new.main(["report", str(target)])

            self.assertEqual(result, 1)
            self.assertEqual(original.read_text(encoding="utf-8"), "existing work")
            self.assertEqual(list(target.iterdir()), [original])


if __name__ == "__main__":
    unittest.main()
