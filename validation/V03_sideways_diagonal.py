# V03  Mecanum sideways and diagonal moves (no turning)
# layout: layouts/validation_floor.json
# needs:  60 cm of clear floor in front and 60 cm to the left of the robot

go.set_odometer_data(x=0, y=0, yaw=0)

go.set_move_dist(x=0, y=30, Vx=20, Vy=20)
o = go.get_odometer_data()
print("RESULT odom_x_after_left", round(o["x"], 2))
print("RESULT odom_y_after_left", round(o["y"], 2))

go.set_move_dist(x=30, y=-30, Vx=20, Vy=20)
o = go.get_odometer_data()
print("RESULT odom_x_after_diag", round(o["x"], 2))
print("RESULT odom_y_after_diag", round(o["y"], 2))
print("RESULT odom_yaw_after_diag", round(o["yaw"], 2))
