# Example 06 - find coloured blocks with the arm camera and "pick" them (adapted from the User Guide, 5.3.2.3).
# layout: layouts/validation_signs.json
# The arm is only approximated: it takes time and updates its state, but does not collide with anything.

beta_go.set_arm_camera_model(index=1)
beta_go.set_ptp_car()
time.sleep(1)
datalist = go.get_arm_camera_obj()
print("blocks seen:", datalist["count"])
for obj in datalist["dl_obj"]:
    x_c = obj["x"] + obj["w"] / 2
    y_c = obj["y"] + obj["h"] / 2
    p_x, p_y = beta_go.imgxy_to_armxy(x_c, y_c, 0)
    m_lite.set_ptpcmd(1, p_x, p_y, 10, 0)
    m_lite.set_ptpcmd(1, p_x, p_y, -8, 0)
    m_lite.set_endeffector_suctioncup(enable=True, on=True)
    print("picked block with id", obj["id"])
    m_lite.set_ptpcmd(1, 200, 0, 60, 0)
    m_lite.set_endeffector_suctioncup(enable=False, on=True)
