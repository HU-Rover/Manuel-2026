import rclpy
from std_msgs.msg import Float32MultiArray, Int32MultiArray


# Stick settings measured on the controller, plus RPM limits.
FORWARD_RAW = 1000
BACKWARD_RAW = 2000
FORWARD_BACK_CENTER = 1496
MAX_DRIVE_RPM = 2000

LEFT_RAW = 2000
RIGHT_RAW = 1000
LEFT_RIGHT_CENTER = 1498
MAX_TURN_RPM = 1250

DEADZONE = 10


def map_rpm(raw, center, positive_end, negative_end, max_rpm):
    offset = raw - center

    # Ignore small stick movements near the center.
    if abs(offset) <= DEADZONE:
        return 0.0

    if offset * (positive_end - center) > 0:
        rpm = max_rpm * offset / (positive_end - center)
    else:
        rpm = -max_rpm * offset / (negative_end - center)

    return float(max(-max_rpm, min(max_rpm, rpm)))


def on_sticks(msg, rpm_publisher):
    if len(msg.data) != 2:
        return

    left_right, forward_back = msg.data

    drive_rpm = map_rpm(
        forward_back,
        center=FORWARD_BACK_CENTER,
        positive_end=FORWARD_RAW,
        negative_end=BACKWARD_RAW,
        max_rpm=MAX_DRIVE_RPM,
    )
    turn_rpm = map_rpm(
        left_right,
        center=LEFT_RIGHT_CENTER,
        positive_end=LEFT_RAW,
        negative_end=RIGHT_RAW,
        max_rpm=MAX_TURN_RPM,
    )

    # A positive turn gives the right wheels a higher RPM for a left turn.
    left_rpm = drive_rpm - turn_rpm
    right_rpm = drive_rpm + turn_rpm

    rpm_publisher.publish(
        Float32MultiArray(data=[left_rpm, right_rpm])
    )
    print(f"Left: {left_rpm:+.2f} RPM | Right: {right_rpm:+.2f} RPM")


def main():
    rclpy.init()
    node = rclpy.create_node("rc_subscriber")

    rpm_publisher = node.create_publisher(
        Float32MultiArray, "/rc/wheel_rpm", 10
    )
    node.create_subscription(
        Int32MultiArray,
        "/rc/sticks",
        lambda msg: on_sticks(msg, rpm_publisher),
        10,
    )

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()