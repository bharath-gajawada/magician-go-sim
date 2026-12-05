# Example 01 - drive a 60 cm square, flashing the LEDs and beeping at each corner.
# layout: layouts/blank.json
# Runs unchanged in DobotLab Python Lab (needs about 1 m x 1 m of free floor).

go.set_odometer_data(x=0, y=0, yaw=0)
for corner in range(4):
    go.set_move_dist(x=60, y=0, Vx=25, Vy=25)           # cm, cm/s
    go.set_rgb_light("LED_ALL", 1, 0, 160, 255, 0, 0)
    go.set_buzzer_sound(1, 5, 1)
    go.set_rotate(r=90, Vr=60)                           # counter-clockwise, deg/s
    print("corner", corner + 1, go.get_odometer_data())
print("ultrasonic", go.get_ultrasonic_data())
print("battery", go.get_power_voltage())
