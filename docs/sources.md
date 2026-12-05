# Sources

Technical references used by the project:

| Source | Used for |
|---|---|
| *Dobot Magician Go User Guide V1.0* (Shenzhen Yuejiang Technology), e.g. https://digioptima.eu/wp-content/uploads/2023/10/Dobot-Magician-Go-User-Guide-V1.0.pdf | chassis size, speed, battery behaviour, ultrasonic range/sector and safety switch, map size, the `go` / `beta_go` / `m_lite` demo scripts and result formats |
| Dobot Magician Go user-guide listing, https://manuals.plus/dobot/dt-mb-ctr01-magician-go-robotic-arm-manual | unit example (cm, cm/s, deg/s) |
| `dobotkit` (PyPI), https://pypi.org/project/dobotkit/ | CCW-positive rotation verified on hardware; closed-loop firmware caveat |
| DobotLink, https://github.com/Dobot-Arm/DobotLink | background on the JSON-RPC layer that `MagicianGoApi` talks to |
| *Dobot Magician API Description* (arm), https://download.dobot.cc/product-manual/dobot-magician/pdf/en/Dobot-Magician-API-DescriptionV1.2.3.pdf | confirmed this covers the **arm** protocol, not the Go chassis |
| DobotLab Magician Go `MagicianGo.py` API | API names and behavior; a local copy is required with `--api` and is not bundled |
