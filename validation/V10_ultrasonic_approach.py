# V10  Drive toward a wall and stop when the front sensor reads below 12
# layout: layouts/validation_wall.json
# needs:  a wall 20 cm in front of the robot's front edge (same set-up as V09).
#         KEEP A HAND NEAR THE EMERGENCY STOP.
# note:   moves at only 5 cm/s

go.set_odometer_data(x=0, y=0, yaw=0)
polls = 0
go.set_move_speed(x=5, y=0, r=0)
while go.get_ultrasonic_data()["front"] > 12 and polls < 400:
    polls += 1
    time.sleep(0.05)
go.set_move_speed(x=0, y=0, r=0)
time.sleep(0.5)

print("RESULT front_reading_after_stop", round(go.get_ultrasonic_data()["front"], 2))
print("RESULT odom_x_at_stop", round(go.get_odometer_data()["x"], 2))
print("RESULT polls_until_stop", polls)
