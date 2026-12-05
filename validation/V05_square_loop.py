# V05  40 cm square - how close does the robot get back to the start?
# layout: layouts/validation_floor.json
# needs:  60 cm x 60 cm of clear floor in front-left of the robot
# measure (optional): measure the real distance between start and end position:
#         "RESULT measured_closing_error_cm <value>"

go.set_odometer_data(x=0, y=0, yaw=0)
t0 = time.time()
for side in range(4):
    go.set_move_dist(x=40, y=0, Vx=20, Vy=20)
    go.set_rotate(r=90, Vr=40)
t1 = time.time()
o = go.get_odometer_data()
print("RESULT closing_x", round(o["x"], 2))
print("RESULT closing_y", round(o["y"], 2))
print("RESULT closing_yaw", round(o["yaw"], 2))
print("RESULT time_square_s", round(t1 - t0, 2))
