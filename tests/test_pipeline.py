"""Testes locais. Não fazem requisições nem alteram a execução histórica."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import chat_audit
import evaluate
import extract_constraints as extract
import run_audit as audit
from build_restrictions_block import build_restrictions_block


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


class Pipeline(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.stories = load(audit.STORIES_PATH)
        self.dataset = self.folder / "cases.json"
        self.dataset.write_text(json.dumps(self.stories[:1]), encoding="utf-8")

    def extract_block(self, model):
        source = self.folder / "model.json"
        source.write_text(json.dumps(model), encoding="utf-8")
        rules = self.folder / "rules.json"
        with patch.multiple(extract, ONTOLOGY_PATH=source, OUTPUT_PATH=rules,
                            FULL_OUTPUT_PATH=self.folder / "full.json"), contextlib.redirect_stdout(io.StringIO()):
            extract.main()
        return build_restrictions_block(load(rules))

    def test_mutation_reaches_prompt(self):
        model = load(extract.ONTOLOGY_PATH)
        self.assertEqual(self.extract_block(model), (ROOT / "data/restrictions_block.txt").read_text(encoding="utf-8").strip())
        relation = extract.load_elements(model)["HKY9aX6GAqACBBUT"]["item"]
        relation["properties"][0]["cardinality"] = "0..*"
        relation["properties"].reverse()
        line = self.extract_block(model).splitlines()[0]
        self.assertIn("zero ou mais Requirements Engineer", line)
        self.assertNotIn("pelo menos", line)

    def test_partition_change(self):
        model = load(extract.ONTOLOGY_PATH)
        for gs in extract.collect_all(model, "GeneralizationSet"):
            if "mereological" in str(gs.get("name")):
                gs["isDisjoint"] = False
        with self.assertRaises(ValueError):
            self.extract_block(model)

    def test_bounds(self):
        for bad in ["2..1", "1..", None, "-1", "foo"]:
            with self.assertRaises(ValueError):
                extract.bounds(bad)
        self.assertEqual(extract.bounds("0..1"), (0, 1))
        self.assertEqual(extract.bounds("1"), (1, 1))
        self.assertEqual(extract.bounds("*"), (0, None))

    def test_no_answer_in_context(self):
        block = build_restrictions_block(load(audit.RESTRICTIONS_PATH))
        self.assertNotIn("Exemplo de violação", block)
        story = {"id": "test", "story": "Pergunta", "ground_truth": "SEGREDO"}
        self.assertNotIn("SEGREDO", chat_audit.build_system_prompt(block, story))
        self.assertEqual({s["ground_truth"]["restricao_violada"] for s in self.stories}, audit.VALID_RULES | {None})

    def test_reference(self):
        rows = load(evaluate.RESULTS_PATH)
        stories = load(evaluate.STORIES_PATH)
        by_id = evaluate.validate_pairs(rows, stories)
        baseline = evaluate.evaluate_condition([r for r in rows if r["condition"] == "baseline"], by_id, "baseline")
        self.assertEqual(baseline["balanced_status_accuracy"], 0.6364)
        self.assertIsNone(baseline["strict_accuracy"])
        self.assertIsNone(baseline["restriction_identification_rate"])
        self.assertEqual(baseline["entity_on_omissions"]["correct"], 0)
        for broken in (rows[:-1], rows + rows[:1], [dict(rows[0], story="alterada")] + rows[1:]):
            with self.assertRaises(ValueError):
                evaluate.validate_pairs(broken, stories)

    def run_batch(self, response, model="mock"):
        args = ["run", "--run-dir", str(self.folder), "--dataset", str(self.dataset)]
        with patch.object(sys, "argv", args), patch.dict(os.environ, GEMINI_API_KEY="mock-key", GEMINI_MODEL=model), \
                patch.object(audit, "call_gemini", return_value=response) as call, \
                patch.object(audit.time, "sleep"), contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            audit.run()
            return call.call_count

    def test_resume_and_evaluate(self):
        answer = dict(self.stories[0]["ground_truth"], justificativa="ok")
        response = {"candidates": [{"content": {"parts": [{"text": json.dumps(answer)}]}}]}
        self.assertEqual(self.run_batch({}), 2)
        self.assertEqual(self.run_batch(response), 2)
        self.assertEqual(self.run_batch(response), 0)
        self.assertEqual(len(load(self.folder / "results_raw.json")), 2)
        self.assertNotIn("mock-key", (self.folder / "manifest.json").read_text(encoding="utf-8"))
        with self.assertRaises(SystemExit):
            self.run_batch(response, "outro")
        with patch.object(sys, "argv", ["evaluate", "--run-dir", str(self.folder)]), contextlib.redirect_stdout(io.StringIO()):
            evaluate.main()
        self.assertEqual(load(self.folder / "metrics.json")["metadata"]["total_calls"], 2)
