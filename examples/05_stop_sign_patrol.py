# Example 05 - line patrol that pauses at STOP signs (adapted from the Magician Go User Guide, 5.3.1.3).
# layout: layouts/robot_city.json
# Open the layout, run it, and watch the robot stop whenever it sees the "stop" sign.

go.set_trace_speed(speed=20)
beta_go.set_ptp_car()
go.set_auto_trace(trace=1)
for _ in range(1500):
    if beta_go.car_camera_is_detected(sign_name="stop"):     # checked STOP sign
        go.set_trace_speed(speed=0)                          # stop patrol
        go.set_auto_trace(trace=0)
    else:
        go.set_trace_speed(speed=20)                         # resume patrol
        go.set_auto_trace(trace=1)
    time.sleep(0.1)
