"""Host regression checks for compositor directories, including Windows overflow."""
import ast
from pathlib import Path
from types import SimpleNamespace
from typing import Any
import unittest
from unittest.mock import patch


source = Path(__file__).with_name("render_factorio_preset.py")
tree = ast.parse(source.read_text(encoding="utf8"))
functions = ast.Module(body=[node for node in tree.body if isinstance(node, ast.FunctionDef)
    and node.name in {"set_file_output_path", "file_output_path"}], type_ignores=[])
namespace = {"Path": Path, "Any": Any}
exec(compile(functions, str(source), "exec"), namespace)
set_path = namespace["set_file_output_path"]
get_path = namespace["file_output_path"]


class FileOutputPaths(unittest.TestCase):
    def setUp(self):
        mkdir = patch.object(Path, "mkdir")
        self.mkdir = mkdir.start()
        self.addCleanup(mkdir.stop)

    def test_legacy_directory_and_slot_stay_separate(self):
        node = SimpleNamespace(base_path="//Render/Object", file_slots=["mask_"])
        folder = Path("C:/repo/output/asset/Object")
        set_path(node, folder)
        self.assertEqual(get_path(node), str(folder))
        self.assertEqual(node.file_slots, ["mask_"])

    def test_modern_same_drive_directory(self):
        node = SimpleNamespace(directory="///Render/Shadow/", file_name="old/subdir/")
        folder = Path("C:/repo/output/asset/Shadow")
        set_path(node, folder)
        self.assertEqual(get_path(node), str(folder))
        self.assertEqual(node.file_name, "")

    def test_modern_cross_drive_uses_directory_not_relative_filename(self):
        node = SimpleNamespace(directory="C:/repo/Render/Object/", file_name="", file_output_items=[""])
        folder = Path("D:/ESIR/qc/managed/asset/Object")
        set_path(node, folder)
        self.assertEqual(get_path(node), str(folder))
        self.assertEqual(node.file_name, "")
        self.assertEqual(node.file_output_items, [""])
        self.mkdir.assert_called_once_with(parents=True, exist_ok=True)

    def test_named_water_reflection_item_is_retained(self):
        node = SimpleNamespace(directory="///Render/WaterReflection/", file_name="legacy/path/",
                               file_output_items=["WaterReflection"])
        set_path(node, Path("D:/ESIR/qc/asset/WaterReflection"))
        self.assertEqual(node.file_output_items, ["WaterReflection"])
        self.assertEqual(node.file_name, "")

    def test_filename_alone_is_not_a_directory_api(self):
        with self.assertRaisesRegex(ValueError, "Unsupported compositor"):
            set_path(SimpleNamespace(file_name=""), Path("D:/ESIR/qc/asset/Object"))


if __name__ == "__main__":
    unittest.main()
