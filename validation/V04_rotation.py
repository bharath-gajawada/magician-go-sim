# V04  Rotation: +90 (counter-clockwise), -90, then +180. Compare odometer yaw with IMU yaw.
# layout: layouts/validation_floor.json
# needs:  clear floor around the robot (it turns on the spot)
# measure (optional): mark the robot heading on the floor and measure the real angle after +90;
#         add "RESULT measured_yaw_after_90_deg <value>" to the real results.

go.set_odometer_data(x=0, y=0, yaw=0)

t0 = time.time()
go.set_rotate(r=90, Vr=40)
t1 = time.time()
print("RESULT yaw_odom_after_90", round(go.get_odometer_data()["yaw"], 2))
print("RESULT yaw_imu_after_90", round(go.get_imu_angle()["yaw"], 2))
print("RESULT time_rotate_90_s", round(t1 - t0, 2))

go.set_rotate(r=-90, Vr=40)
print("RESULT yaw_odom_after_back_to_0", round(go.get_odometer_data()["yaw"], 2))
print("RESULT yaw_imu_after_back_to_0", round(go.get_imu_angle()["yaw"], 2))

go.set_rotate(r=180, Vr=60)
yaw = go.get_odometer_data()["yaw"]
print("RESULT yaw_odom_after_180_abs", round(abs(yaw), 2))
o = go.get_odometer_data()
print("RESULT odom_x_after_rotations", round(o["x"], 2))
print("RESULT odom_y_after_rotations", round(o["y"], 2))
