# Example 07 - drive back and forth while reading every sensor once a second.
# layout: layouts/room.json
# Handy to see what each DobotLab call returns (open "Log sensor reads" to watch the raw calls as well).

go.set_odometer_data(x=0, y=0, yaw=0)
go.set_move_speed(x=10, y=0, r=0)
for second in range(8):
    time.sleep(1)
    print("t=%d" % second,
          "odom", go.get_odometer_data(),
          "us", go.get_ultrasonic_data(),
          "imu", go.get_imu_angle(),
          "battery", go.get_power_voltage())
go.set_move_speed(x=0, y=0, r=0)
print("gyro/accel:", go.get_imu_speed())
