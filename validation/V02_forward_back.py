# V02  Straight line: forward 50 cm, then back 50 cm
# layout: layouts/validation_floor.json
# needs:  1 m of clear floor in front of the robot; robot facing +x
# measure (optional): tape-measure the real distance travelled and add a line
#         "RESULT measured_forward_cm <value>" to the real-robot results file.

go.set_odometer_data(x=0, y=0, yaw=0)

t0 = time.time()
go.set_move_dist(x=50, y=0, Vx=20, Vy=20)
t1 = time.time()
o = go.get_odometer_data()
print("RESULT odom_x_after_fwd", round(o["x"], 2))
print("RESULT odom_y_after_fwd", round(o["y"], 2))
print("RESULT odom_yaw_after_fwd", round(o["yaw"], 2))
print("RESULT time_fwd_50cm_s", round(t1 - t0, 2))

go.set_move_dist(x=-50, y=0, Vx=20, Vy=20)
o = go.get_odometer_data()
print("RESULT odom_x_after_back", round(o["x"], 2))
print("RESULT odom_y_after_back", round(o["y"], 2))
