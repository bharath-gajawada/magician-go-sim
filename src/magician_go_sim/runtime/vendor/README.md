# Local API source

This project does not include DobotLab's `MagicianGo.py`. To run scripts, provide a local copy with
`go-sim gui --api PATH` or `go-sim run SCRIPT --api PATH`. The simulator imports its `MagicianGoApi` class
with stand-ins for the DobotLab `..pause.pauselab` import. See [the source list](../../../../docs/sources.md).
