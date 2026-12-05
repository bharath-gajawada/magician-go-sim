# V09  Ultrasonic sensors, robot standing still
# layout: layouts/validation_wall.json
# needs:  place a flat wall/box 20 cm in front of the FRONT EDGE of the robot, perpendicular to its heading.
#         Keep the other three sides clear for at least 40 cm.
# note:   the robot does not move

front, back, left, right = [], [], [], []
for i in range(10):
    d = go.get_ultrasonic_data()
    front.append(d["front"]); back.append(d["back"]); left.append(d["left"]); right.append(d["right"])
    time.sleep(0.1)

print("RESULT us_front_mean", round(sum(front) / len(front), 2))
print("RESULT us_front_min", round(min(front), 2))
print("RESULT us_front_max", round(max(front), 2))
print("RESULT us_back_mean", round(sum(back) / len(back), 2))
print("RESULT us_left_mean", round(sum(left) / len(left), 2))
print("RESULT us_right_mean", round(sum(right) / len(right), 2))
