# Example 03 - wander and turn away from obstacles using the four ultrasonic sensors (range 30 cm).
# layout: layouts/obstacle_course.json

go.set_odometer_data(x=0, y=0, yaw=0)
for _ in range(600):
    d = go.get_ultrasonic_data()
    if d["front"] < 25:
        go.set_move_speed(x=0, y=0, r=0)
        go.set_rotate(r=90 if d["left"] >= d["right"] else -90, Vr=60)
    else:
        go.set_move_speed(x=20, y=0, r=0)
    time.sleep(0.1)
go.set_move_speed(x=0, y=0, r=0)
