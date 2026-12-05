# Layout editor

Everything is in **centimetres**. The floor can be any size from 50 to 5000 cm (the official Dobot map is 328 × 235 cm).

## Tools (left column, or press the letter)
| Key | Tool | Use |
|---|---|---|
| V | Select / move | click to select, drag to move. A selected **wall** shows corner squares (resize) and a round knob (rotate; hold Shift for 15° steps) |
| W | Wall | drag a rectangle; a plain click-drag becomes a 3 cm thick wall |
| S | Start pose | click to place, drag to aim. The odometer's (0, 0, 0) is this pose |
| P | Waypoint | numbered markers that turn amber when the robot reaches them |
| L | Line track | click points of the black line. *Close line loop* joins the ends. Closed loops are followed round and round |
| O | Camera object | coloured block/ball/cylinder seen by the arm camera (ids: red 0, yellow 1, blue 2, green 3) |
| T | Tag | numbered tag for `get_arm_camera_tag` |
| G | Sign | guide sign (`stop`, `left`, `right`, `uturn`, `wh`, `apt`, `spm`) for `beta_go.car_camera_is_detected` |
| E | Erase | click an item to delete it |

## Editing
- **Properties panel** (below the tools): type exact numbers for any item – wall centre/size/angle, start heading, sign facing (visual only), …
- **Undo / redo:** `Ctrl+Z`, `Ctrl+Y` (or `Ctrl+Shift+Z`) – up to 200 steps. **Duplicate** `Ctrl+D`. **Delete** `Del`.
- **Arrow keys** nudge the selection by the snap size (Shift = 10 cm). `R` / `Shift+R` rotate walls, signs and the start pose by 15°.
- **Right-click** an item for Properties / Duplicate / Rotate / Delete. Right-drag on empty floor pans.
- **Snap** (toolbar): Off, 1, 5, 10 or 25 cm.
- Editing is locked while a script runs; press Stop first.

## Templates (File ▸ New from template)
`blank`, `room` (obstacles + waypoints), `corridor` (L-shape), `maze` (4 × 3 cells), `line_track` (oval),
`warehouse` (aisles, blocks, tag), `obstacle_course`, `robot_city` (328 × 235 cm, ring road and signs – *approximate*).
`go-sim templates --export DIR` writes them as JSON.

## Background floor plan
**File ▸ Set background image…** (needs Pillow) lays a picture of your real floor or map under the layout so you can
trace walls over it. Enter how wide the picture is in real life; fine-tune position, width and opacity in
**Background settings…**. It is a drawing aid only – it never affects the simulation.

## File format
Layouts are JSON (`layouts/*.json`, version 2, cm). Hand-edit freely:

```json
{ "version": 2, "name": "Room", "floor": {"width": 300, "height": 200},
  "start": {"x": 40, "y": 40, "yaw": 0},
  "walls": [{"cx": 120, "cy": 100, "w": 8, "h": 70, "angle": 0}],
  "line": [[40, 40], [260, 40]],
  "objects": [{"x": 90, "y": 60, "color": "red", "shape": "cube"}],
  "tags": [{"x": 50, "y": 50, "tag_id": 1}],
  "signs": [{"x": 150, "y": 55, "name": "stop", "angle": 0}],
  "waypoints": [{"x": 60, "y": 150}] }
```
Version 1 files (millimetres, axis-aligned walls) are converted automatically when opened.
A script can name its layout in a comment on its first lines: `# layout: layouts/room.json`.
