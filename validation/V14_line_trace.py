# V14  Automatic line tracing for 20 s on a closed black-line track
# layout: layouts/validation_line.json
# needs:  the Dobot map or a black line track (closed loop, gentle curves) under the robot, facing along the line.
#         Be ready to press the emergency stop.

go.set_odometer_data(x=0, y=0, yaw=0)
go.set_trace_pid(p=0.5, i=0, d=0.5)
go.set_trace_speed(speed=20)
go.set_auto_trace(trace=1)
angles = []
t0 = time.time()
while time.time() - t0 < 20:
    angles.append(abs(go.get_trace_angle()["angle"]))
    time.sleep(0.5)
go.set_auto_trace(trace=0)
go.set_trace_speed(speed=0)
time.sleep(0.5)

o = go.get_odometer_data()
print("RESULT trace_odom_x", round(o["x"], 1))
print("RESULT trace_odom_y", round(o["y"], 1))
print("RESULT trace_mean_abs_angle", round(sum(angles) / len(angles), 1))
print("RESULT trace_max_abs_angle", round(max(angles), 1))
