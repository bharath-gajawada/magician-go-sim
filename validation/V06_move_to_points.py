# V06  Absolute moves with set_move_pos (odometer coordinates, cm)
# layout: layouts/validation_floor.json
# needs:  60 cm x 60 cm clear floor in front-left of the robot

go.set_odometer_data(x=0, y=0, yaw=0)
go.set_rotate(r=30, Vr=40)            # start misaligned on purpose
points = [(40, 0), (40, 40), (0, 40), (0, 0)]
for i, (x, y) in enumerate(points):
    go.set_move_pos(x=x, y=y, s=20)
    o = go.get_odometer_data()
    print("RESULT pos%d_x" % (i + 1), round(o["x"], 2))
    print("RESULT pos%d_y" % (i + 1), round(o["y"], 2))
print("RESULT final_yaw", round(go.get_odometer_data()["yaw"], 2))
