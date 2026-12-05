# V01  Odometer reset and first reads  (no motion)
# layout: layouts/validation_floor.json
# needs:  robot switched on and connected in DobotLab (Bluetooth or wired control mode)
# note:   safe - the robot does not move

go.set_odometer_data(x=0, y=0, yaw=0)
o = go.get_odometer_data()
print("RESULT odom_x_after_reset", round(o["x"], 2))
print("RESULT odom_y_after_reset", round(o["y"], 2))
print("RESULT odom_yaw_after_reset", round(o["yaw"], 2))

b = go.get_power_voltage()
print("RESULT battery_voltage_v", round(b["powerVoltage"], 2))
print("RESULT battery_percent", round(b["powerPercentage"], 1))

a = go.get_imu_angle()
print("RESULT imu_roll", round(a["roll"], 2))
print("RESULT imu_pitch", round(a["pitch"], 2))
