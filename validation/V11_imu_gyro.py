# V11  IMU: drift while standing still, then yaw and gyro during a turn
# layout: layouts/validation_floor.json
# needs:  clear floor around the robot (it turns on the spot)

a0 = go.get_imu_angle()["yaw"]
time.sleep(10)
a1 = go.get_imu_angle()["yaw"]
print("RESULT imu_drift_10s_deg", round(a1 - a0, 2))

go.set_move_speed(x=0, y=0, r=45)
time.sleep(1)
print("RESULT gyro_z_while_turning_45", round(go.get_imu_speed()["gz"], 1))
time.sleep(1)
go.set_move_speed(x=0, y=0, r=0)
time.sleep(0.5)
print("RESULT imu_yaw_change_deg", round(go.get_imu_angle()["yaw"] - a1, 1))
