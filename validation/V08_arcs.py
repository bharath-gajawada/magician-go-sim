# V08  Arc moves: quarter circle counter-clockwise (radius 30 cm), then about a given centre
# layout: layouts/validation_floor.json
# needs:  80 cm x 80 cm clear floor in front-left of the robot

go.set_odometer_data(x=0, y=0, yaw=0)

go.set_arc_rad(velocity=20, radius=30, angle=90, mode=0)
o = go.get_odometer_data()
print("RESULT arc1_x", round(o["x"], 2))
print("RESULT arc1_y", round(o["y"], 2))
print("RESULT arc1_yaw", round(o["yaw"], 2))

go.set_arc_cent(velocity=20, x=0, y=30, angle=90, mode=0)
o = go.get_odometer_data()
print("RESULT arc2_x", round(o["x"], 2))
print("RESULT arc2_y", round(o["y"], 2))
print("RESULT arc2_yaw", round(o["yaw"], 2))
