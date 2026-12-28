"""Regression tests for citation checks in reports split into chapter files.

Run with: python -m unittest discover -s tools -p 'test_*.py'
"""
import tempfile
import unittest
from pathlib import Path

import check


class ReportCitationTests(unittest.TestCase):
    def test_nested_inputs_are_expanded_for_citation_checks(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / "chapters/sections").mkdir(parents=True)
            main = folder / "main.tex"
            main.write_text(r"\input{chapters/body}", encoding="utf-8")
            (folder / "chapters/body.tex").write_text(
                r"\input{chapters/sections/details}", encoding="utf-8"
            )
            (folder / "chapters/sections/details.tex").write_text(
                r"Source \cite{guide} supports the report.", encoding="utf-8"
            )

            expanded = check.expand_inputs(main)

            self.assertIn(r"\cite{guide}", expanded)
            self.assertNotIn(r"\input{chapters/sections/details}", expanded)

    def check_report(self, body: str, references: str) -> list[str]:
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / "chapters").mkdir()
            (folder / "main.tex").write_text(
                r"""\documentclass{utmreport}
\tableofcontents
\begin{utmabstract}
Example abstract.
\utmkeywords{reports, citations, references, chapters, testing}
\end{utmabstract}
\utmintroduction
\input{chapters/body}
\utmconclusions
\input{chapters/references}
""",
                encoding="utf-8",
            )
            (folder / "chapters/body.tex").write_text(body, encoding="utf-8")
            (folder / "chapters/references.tex").write_text(
                references, encoding="utf-8"
            )
            failures = []
            check.check_user_report(folder, failures)
            return failures

    def test_grouped_citations_match_references_in_another_chapter(self):
        failures = self.check_report(
            r"Sources \cite{guide, manual} support the report.",
            r"""\begin{thebibliography}{9}
\bibitem{guide} Example guide.
\bibitem[2]{manual} Example manual.
\end{thebibliography}
""",
        )
        self.assertEqual(failures, [])

    def test_commented_reference_does_not_satisfy_a_citation(self):
        failures = self.check_report(
            r"Source \cite{guide} supports the report.",
            r"% \bibitem{guide} Removed guide.",
        )
        self.assertEqual(failures, [r"main.tex: \cite{guide} has no \bibitem"])

    def test_commented_citation_does_not_count_as_using_a_reference(self):
        failures = self.check_report(
            r"% Source \cite{guide} was removed.",
            r"\bibitem{guide} Example guide.",
        )
        self.assertEqual(failures, ["main.tex: reference 'guide' is never cited"])


if __name__ == "__main__":
    unittest.main()
