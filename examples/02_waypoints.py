# Example 02 - visit the three waypoints of the "room" template with set_move_pos (odometer cm).
# layout: layouts/room.json
# The room template starts the robot at (40, 40); waypoints are at (60,150), (160,160), (260,60).

go.set_odometer_data(x=0, y=0, yaw=0)
for x, y in [(20, 110), (120, 120), (220, 20)]:          # odometer = world - start
    go.set_move_pos(x=x, y=y, s=30)
    print("at", go.get_odometer_data(), "front clearance:", go.get_ultrasonic_data()["front"])
