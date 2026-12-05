"""Script headers (`# layout: ...`) and layout lookup shared by the CLI, GUI and tests."""
from __future__ import annotations

import os
import re
from typing import Optional

from ..core.layout import Layout

_HEADER = re.compile(r"^#\s*layout:\s*(\S+)", re.M)


def layout_ref(source: str) -> Optional[str]:
    m = _HEADER.search(source)
    return m.group(1) if m else None


def find_file(ref: str, script_path: Optional[str] = None) -> Optional[str]:
    """Resolve a relative path from a script header: script dir, its parents, then the working directory."""
    if os.path.isabs(ref):
        return ref if os.path.exists(ref) else None
    bases = []
    if script_path:
        d = os.path.dirname(os.path.abspath(script_path))
        for _ in range(3):
            bases.append(d)
            d = os.path.dirname(d)
    bases.append(os.getcwd())
    for b in bases:
        cand = os.path.join(b, ref)
        if os.path.exists(cand):
            return cand
    return None


def layout_for_script(source: str, script_path: Optional[str] = None) -> Optional[Layout]:
    ref = layout_ref(source)
    if not ref:
        return None
    path = find_file(ref, script_path)
    return Layout.load(path) if path else None
