"""Snapshot-based undo / redo for the layout editor."""
from __future__ import annotations

import json
from typing import Callable, List, Optional

from ..core.layout import Layout


class History:
    def __init__(self, limit: int = 200):
        self.limit = limit
        self._undo: List[str] = []
        self._redo: List[str] = []

    @staticmethod
    def _snap(layout: Layout) -> str:
        return json.dumps(layout.to_dict(), sort_keys=True)

    def checkpoint(self, layout: Layout) -> bool:
        """Record the layout as it is *before* a change. Returns False if nothing changed since the last one."""
        s = self._snap(layout)
        if self._undo and self._undo[-1] == s:
            return False
        self._undo.append(s)
        del self._undo[:-self.limit]
        self._redo.clear()
        return True

    def can_undo(self) -> bool:
        return bool(self._undo)

    def can_redo(self) -> bool:
        return bool(self._redo)

    def undo(self, current: Layout) -> Optional[Layout]:
        if not self._undo:
            return None
        self._redo.append(self._snap(current))
        return Layout.from_dict(json.loads(self._undo.pop()))

    def redo(self, current: Layout) -> Optional[Layout]:
        if not self._redo:
            return None
        self._undo.append(self._snap(current))
        return Layout.from_dict(json.loads(self._redo.pop()))

    def clear(self) -> None:
        self._undo.clear()
        self._redo.clear()
