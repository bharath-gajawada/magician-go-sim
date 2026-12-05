"""Imports a locally supplied DobotLab API class against stubbed pause helpers."""
from __future__ import annotations

import functools
import importlib.util
import os
import sys
import types
from typing import Optional

from ..core.engine import Engine
from .rpc_mock import RpcAdapter

_PKG = "dobotlab_sim_pkg"
DEFAULT_API_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor", "MagicianGo.py")
_active_engine: Optional[Engine] = None


class PauseLab:
    """Stand-in for `..pause.pauselab.PauseLab` (not included in the upload)."""

    def __init__(self, *a, **k):
        pass

    def on_pause(self):
        if _active_engine is not None:
            _active_engine.check()


def pause(func):
    """Stand-in for the `pause` decorator: honours the simulator's Pause / Stop buttons."""
    @functools.wraps(func)
    def wrapper(self, *args, **kwargs):
        if _active_engine is not None:
            _active_engine.check()
        result = func(self, *args, **kwargs)
        if _active_engine is not None:
            _active_engine.check()
        return result

    return wrapper


def load_api_module(path: str = DEFAULT_API_PATH):
    """Import the API class so its `from ..pause.pauselab import` works."""
    if not os.path.isfile(path):
        raise FileNotFoundError(
            f"MagicianGoApi source not found: {path}. Supply a local file with --api PATH."
        )
    for name in (_PKG, _PKG + ".api", _PKG + ".pause"):
        if name not in sys.modules:
            m = types.ModuleType(name)
            m.__path__ = []
            sys.modules[name] = m
    stub = types.ModuleType(_PKG + ".pause.pauselab")
    stub.PauseLab, stub.pause = PauseLab, pause
    sys.modules[_PKG + ".pause.pauselab"] = stub
    sys.modules[_PKG + ".pause"].pauselab = stub
    name = _PKG + ".api.MagicianGo"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load MagicianGoApi source: {path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def make_go(engine: Engine, api_path: Optional[str] = None, port_name: str = "SIM_PORT"):
    """A MagicianGoApi instance from a local API file, wired to the simulated DobotLink adapter."""
    global _active_engine
    _active_engine = engine
    mod = load_api_module(api_path or DEFAULT_API_PATH)
    return mod.MagicianGoApi(RpcAdapter(engine), port_name=port_name)
