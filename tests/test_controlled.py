"""Invariantes locais do desenho pareado. Não consultam a API."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import controlled as exp


class ControlledTest(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.folder = Path(workspace.name)
        self.manifest = self.folder / "manifest.json"
        self.audit = exp.audit
        self.stories = exp.read(self.audit.STORIES_PATH)
        block = self.audit.build_restrictions_block(exp.read(self.audit.RESTRICTIONS_PATH))
        prompts = []
        for s in self.stories:
            for name, file in [("baseline", self.audit.PROMPT_BASELINE),
                               ("augmented", self.audit.PROMPT_AUGMENTED)]:
                text = file.read_text(encoding="utf8").replace("{restrictions_block}", block)
                prompts.append(dict(story_id=s["id"], condition=name, text=text.replace("{story}", s["story"])))
        self.config = dict(model="mock", generation=self.audit.GENERATION,
                           stories=self.stories, prompts=prompts)
        (self.folder / "results_raw.json").write_text("[]", encoding="utf8")

    def prepare(self):
        self.manifest.write_text(json.dumps(self.config), encoding="utf8")
        with patch.object(exp, "V2", self.folder), patch.object(exp, "validate_pairs"):
            return exp.prepare()[2]

    def test_order_and_fixed_story(self):
        plans = self.prepare()
        self.assertEqual(len(plans), 48)
        examples = (exp.ROOT / "prompts/examples_controlled.txt").read_text(encoding="utf8").strip()
        for i, s in enumerate(self.stories):
            pair = plans[2*i:2*i+2]
            self.assertEqual([v for _, v, _ in pair], ["simple", "examples"][::(-1 if i%2 else 1)])
            texts = {label:text for story, label, text in pair}
            for text in texts.values():
                self.assertEqual(text.count(s["story"]), 1)
                self.assertNotIn("ground_truth", text)
            control = self.config["prompts"][2*i+1]["text"]
            self.assertEqual(texts["examples"].replace("\n\n"+examples, ""), control)
            changed = {b.split(":")[0] for b,c in zip(texts["simple"].splitlines(), control.splitlines()) if b != c}
            self.assertEqual(changed, {"R1","R2","R4","R5","R6"})

    def test_prompt_mismatch_blocks_reuse(self):
        self.config["prompts"][0]["text"] += " alteração"
        with self.assertRaisesRegex(ValueError, "prompts"):
            self.prepare()

    def test_generation_mismatch_blocks_reuse(self):
        self.config["generation"] = {"temperature": 1}
        with self.assertRaisesRegex(ValueError, "parâmetros"):
            self.prepare()
