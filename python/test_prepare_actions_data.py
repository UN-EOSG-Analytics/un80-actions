import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "python" / "prepare_actions_data.py"


def seed_published_data(root):
    target = root / "public" / "data" / "actions.json"
    target.parent.mkdir(parents=True)
    target.write_bytes((ROOT / "public" / "data" / "actions.json").read_bytes())


class PrepareActionsDataTest(unittest.TestCase):
    def test_blank_rows_are_ignored_and_products_are_updated(self):
        records = json.loads(
            (ROOT / "data" / "input" / "actions_raw.json").read_text(
                encoding="utf-8"
            )
        )
        records = [row for row in records if any(row.values())]
        records[0]["product_name"] = "<div>Updated <span>product</span></div>"
        records.extend([{}, {}, {}])

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            seed_published_data(root)
            input_dir = root / "data" / "input"
            input_dir.mkdir(parents=True)
            (input_dir / "actions_raw.json").write_text(
                json.dumps(records), encoding="utf-8"
            )
            result = subprocess.run(
                [sys.executable, "-X", "utf8", str(SCRIPT)],
                cwd=root,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            output = json.loads(
                (root / "public" / "data" / "actions.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(len(output), 90)
            self.assertTrue(all(row["action_number"] for row in output))
            action = next(
                row
                for row in output
                if row["action_number"] == int(records[0]["action_number"])
                and row["work_package_number"] == int(records[0]["work_package_number"])
            )
            self.assertEqual(
                action["written_products"], [{"name": "Updated product", "url": None}]
            )

    def test_split_anchors_for_the_same_url_are_one_product(self):
        records = json.loads(
            (ROOT / "data" / "input" / "actions_raw.json").read_text(
                encoding="utf-8"
            )
        )
        records = [row for row in records if any(row.values())]
        action = next(row for row in records if int(row["action_number"]) == 15)
        action["product_name"] = (
            '<div><ul><li>'
            '<a href="https://www.un.org/example">'
            "Review (A/80/798"
            "</a>-"
            '<a href="https://www.un.org/example">'
            "S/2026/600)"
            "</a>"
            "</li></ul></div>"
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            seed_published_data(root)
            input_dir = root / "data" / "input"
            input_dir.mkdir(parents=True)
            (input_dir / "actions_raw.json").write_text(
                json.dumps(records), encoding="utf-8"
            )
            result = subprocess.run(
                [sys.executable, "-X", "utf8", str(SCRIPT)],
                cwd=root,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            output = json.loads(
                (root / "public" / "data" / "actions.json").read_text(
                    encoding="utf-8"
                )
            )
            action_output = next(row for row in output if row["action_number"] == 15)
            self.assertEqual(
                action_output["written_products"],
                [{
                    "name": "Review (A/80/798-S/2026/600)",
                    "url": "https://www.un.org/example",
                }],
            )

    def test_empty_action_entities_keeps_published_values(self):
        records = json.loads(
            (ROOT / "data" / "input" / "actions_raw.json").read_text(
                encoding="utf-8"
            )
        )
        records = [row for row in records if any(row.values())]
        for index, row in enumerate(records):
            row["action_entities"] = f"ENTITY-{index}"

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            input_path = root / "data" / "input" / "actions_raw.json"
            input_path.parent.mkdir(parents=True)
            output_path = root / "public" / "data" / "actions.json"

            def run():
                input_path.write_text(json.dumps(records), encoding="utf-8")
                return subprocess.run(
                    [sys.executable, "-X", "utf8", str(SCRIPT)],
                    cwd=root,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                )

            def entities():
                return {
                    (row["action_number"], row["sub_action_details"]): row[
                        "action_entities"
                    ]
                    for row in json.loads(output_path.read_text(encoding="utf-8"))
                }

            result = run()
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            published = entities()

            # Reordered rows, including sub-actions, must keep their own values.
            records.reverse()
            for row in records:
                row["action_entities"] = ""
            result = run()
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(entities(), published)

            # With nothing published to fall back on, the guard still applies.
            output_path.unlink()
            result = run()
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("'action_entities' is completely null", result.stderr)

    def test_missing_nonempty_record_fails_validation(self):
        records = json.loads(
            (ROOT / "data" / "input" / "actions_raw.json").read_text(
                encoding="utf-8"
            )
        )
        records = [row for row in records if any(row.values())][1:]

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            input_dir = root / "data" / "input"
            input_dir.mkdir(parents=True)
            (input_dir / "actions_raw.json").write_text(
                json.dumps(records), encoding="utf-8"
            )
            result = subprocess.run(
                [sys.executable, "-X", "utf8", str(SCRIPT)],
                cwd=root,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Expected 90 non-empty records, got 89", result.stderr)
            self.assertFalse((root / "public" / "data" / "actions.json").exists())


if __name__ == "__main__":
    unittest.main()
