# V12  Battery readings before and after 60 s of driving back and forth
# layout: layouts/validation_floor.json
# needs:  1 m of clear floor in front of the robot. Use a charged battery (above 50 %).
# note:   drain over 60 s is tiny; for a meaningful comparison repeat for 10+ minutes on both sides.

b0 = go.get_power_voltage()
t0 = time.time()
while time.time() - t0 < 60:
    go.set_move_dist(x=40, y=0, Vx=20, Vy=20)
    go.set_move_dist(x=-40, y=0, Vx=20, Vy=20)
b1 = go.get_power_voltage()
print("RESULT battery_voltage_start_v", round(b0["powerVoltage"], 2))
print("RESULT battery_voltage_end_v", round(b1["powerVoltage"], 2))
print("RESULT battery_percent_start", round(b0["powerPercentage"], 1))
print("RESULT battery_percent_end", round(b1["powerPercentage"], 1))
