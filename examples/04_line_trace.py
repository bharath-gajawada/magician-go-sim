# Example 04 - automatic line tracing round a closed oval track, printing the camera angle.
# layout: layouts/line_track.json

go.set_trace_pid(p=0.5, i=0, d=0.5)
go.set_trace_speed(speed=20)
go.set_auto_trace(trace=1)
for _ in range(40):
    print("line angle:", go.get_trace_angle())
    time.sleep(1)
go.set_auto_trace(trace=0)
go.set_trace_speed(speed=0)
