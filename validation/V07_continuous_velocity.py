# V07  Continuous velocity commands: 20 cm/s for 3 s, then spin at 30 deg/s for 3 s
# layout: layouts/validation_floor.json
# needs:  1 m of clear floor in front of the robot

go.set_odometer_data(x=0, y=0, yaw=0)

t0 = time.time()
go.set_move_speed(x=20, y=0, r=0)
time.sleep(3)
go.set_move_speed(x=0, y=0, r=0)
time.sleep(0.5)
print("RESULT elapsed_forward_phase_s", round(time.time() - t0, 2))
o = go.get_odometer_data()
print("RESULT odom_x_after_3s_at_20", round(o["x"], 2))
print("RESULT odom_y_after_3s_at_20", round(o["y"], 2))

go.set_move_speed(x=0, y=0, r=30)
time.sleep(3)
go.set_move_speed(x=0, y=0, r=0)
time.sleep(0.5)
print("RESULT yaw_after_3s_at_30", round(go.get_odometer_data()["yaw"], 2))
