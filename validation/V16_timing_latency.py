# V16  Timing: how long do API calls and a basic move take?
# layout: layouts/validation_floor.json
# needs:  1 m of clear floor in front of the robot

t0 = time.time()
for i in range(20):
    go.get_odometer_data()
print("RESULT time_per_odometer_read_s", round((time.time() - t0) / 20, 3))

t0 = time.time()
for i in range(20):
    go.get_ultrasonic_data()
print("RESULT time_per_ultrasonic_read_s", round((time.time() - t0) / 20, 3))

t0 = time.time()
go.set_move_dist(x=20, y=0, Vx=20, Vy=20)
print("RESULT time_move_20cm_at_20_s", round(time.time() - t0, 2))
t0 = time.time()
go.set_move_dist(x=-20, y=0, Vx=50, Vy=50)
print("RESULT time_move_20cm_at_50_s", round(time.time() - t0, 2))
