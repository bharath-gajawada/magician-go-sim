# V13  LEDs and buzzer (visual check - watch the four corner LEDs and listen)
# layout: layouts/validation_floor.json
# note:   the robot does not move. Expected: red, green, blue, yellow, then all white, then three beeps.

colors = [("LED_1", 255, 0, 0), ("LED_2", 0, 255, 0), ("LED_3", 0, 0, 255), ("LED_4", 255, 255, 0)]
for name, r, g, b in colors:
    go.set_rgb_light(name, 1, r, g, b, 0, 0)
    time.sleep(0.5)
go.set_rgb_light("LED_ALL", 1, 255, 255, 255, 0, 0)
time.sleep(1)
for tone in (1, 3, 5):
    go.set_buzzer_sound(1, tone, 1)
    time.sleep(0.3)
go.set_rgb_light("LED_ALL", 1, 0, 0, 0, 0, 0)
print("RESULT led_buzzer_sequence_done", 1)
