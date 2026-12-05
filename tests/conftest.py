import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))


def pytest_collection_modifyitems(items):
    api_path = os.path.join(ROOT, "src", "magician_go_sim", "runtime", "vendor", "MagicianGo.py")
    if os.path.isfile(api_path):
        return

    api_free = {
        "tests/test_core.py::test_wrap180",
        "tests/test_core.py::test_sat_and_rays_with_rotated_wall",
        "tests/test_core.py::test_layout_roundtrip_and_templates",
        "tests/test_core.py::test_v1_millimetre_layout_is_migrated",
        "tests/test_runtime.py::test_missing_api_file_has_actionable_error",
        "tests/test_validation.py::test_compare_flags_differences_and_suggests_scales",
        "tests/test_gui.py::test_draw_resize_rotate_wall_and_undo_redo",
        "tests/test_gui.py::test_move_item_with_snap_and_properties_panel",
        "tests/test_gui.py::test_start_pose_aim_and_engine_follows",
        "tests/test_gui.py::test_templates_duplicate_delete_and_keyboard",
        "tests/test_gui.py::test_save_and_open_roundtrip_and_background",
    }
    skip = pytest.mark.skip(reason="requires a local DobotLab MagicianGo.py; see docs/getting-started.md")
    for item in items:
        if item.nodeid.replace("\\", "/") not in api_free:
            item.add_marker(skip)
