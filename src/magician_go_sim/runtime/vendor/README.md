# Local DobotLab API file

The simulator does not bundle DobotLab's `MagicianGo.py`. To run scripts that call `go` functions, provide a local copy:

```bash
go-sim gui --api PATH_TO_MAGICIANGO_PY
go-sim run SCRIPT.py --api PATH_TO_MAGICIANGO_PY
```

In this context, **API** means the Python class and functions DobotLab scripts call to control the Magician Go and read
its sensors. The simulator loads the `MagicianGoApi` class from the supplied file, then runs supported calls against
the virtual robot; it does not connect to physical hardware.

The simulator supplies stand-ins for DobotLab's `pause.pauselab` import. See [sources and acknowledgements](../../../../docs/sources.md).
