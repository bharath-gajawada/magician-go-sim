# V15  Chassis camera sign detection and arm camera block detection
# layout: layouts/validation_signs.json
# needs:  a STOP sign about 30 cm in front of the robot; one red and one blue block on the pallet
#         (arm in camera position). If you have no sign/blocks the expected values are 0 / False.

beta_go.set_arm_camera_model(index=1)
time.sleep(1)
print("RESULT sign_stop_detected", int(bool(beta_go.car_camera_is_detected(sign_name="stop"))))
print("RESULT sign_wh_detected", int(bool(beta_go.car_camera_is_detected(sign_name="wh"))))

data = go.get_arm_camera_obj()
print("RESULT arm_block_count", data["count"])
ids = sorted(int(o["id"]) for o in data["dl_obj"])
print("RESULT arm_block_ids", "-".join(str(i) for i in ids) if ids else "none")
