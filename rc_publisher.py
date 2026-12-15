import struct

import rclpy
import serial
from std_msgs.msg import Float32MultiArray, Int32MultiArray


ARDUINO_PORT = "/dev/ttyUSB0"
ARDUINO_BAUD = 115200

STM_BAUD = 115200

# Replace these paths with the USB device path for each wheel.
STM_FRONT_LEFT_PORT = "/dev/serial/by-id/SOL_ON"
STM_REAR_LEFT_PORT = "/dev/serial/by-id/SOL_ARKA"
STM_FRONT_RIGHT_PORT = "/dev/serial/by-id/SAG_ON"
STM_REAR_RIGHT_PORT = "/dev/serial/by-id/SAG_ARKA"


def send_rpm_to_stm(msg, left_ports, right_ports):
    if len(msg.data) != 2:
        return

    left_rpm, right_rpm = msg.data

    # Each STM32 gets one 4-byte little-endian float.
    left_packet = struct.pack("<f", left_rpm)
    right_packet = struct.pack("<f", right_rpm)

    for port in left_ports:
        port.write(left_packet)

    for port in right_ports:
        port.write(right_packet)


def main():
    rclpy.init()
    node = rclpy.create_node("rc_serial")

    sticks_publisher = node.create_publisher(
        Int32MultiArray, "/rc/sticks", 10
    )

    try:
        with (
            serial.Serial(ARDUINO_PORT, ARDUINO_BAUD, timeout=0.02) as arduino,
            serial.Serial(STM_FRONT_LEFT_PORT, STM_BAUD, write_timeout=0.1) as front_left,
            serial.Serial(STM_REAR_LEFT_PORT, STM_BAUD, write_timeout=0.1) as rear_left,
            serial.Serial(STM_FRONT_RIGHT_PORT, STM_BAUD, write_timeout=0.1) as front_right,
            serial.Serial(STM_REAR_RIGHT_PORT, STM_BAUD, write_timeout=0.1) as rear_right,
        ):
            left_ports = (front_left, rear_left)
            right_ports = (front_right, rear_right)

            node.create_subscription(
                Float32MultiArray,
                "/rc/wheel_rpm",
                lambda msg: send_rpm_to_stm(msg, left_ports, right_ports),
                1,
            )

            pending = bytearray()

            while rclpy.ok():
                rclpy.spin_once(node, timeout_sec=0)

                # Keep partial data until Arduino sends the end of the line.
                pending.extend(arduino.readline())
                if not pending.endswith(b"\n"):
                    continue

                fields = pending.split()
                pending.clear()

                # Arduino sends 11 values per line. We use the first two.
                if len(fields) != 11:
                    continue

                try:
                    left_right = int(fields[0])
                    forward_back = int(fields[1])
                except ValueError:
                    continue

                sticks_publisher.publish(
                    Int32MultiArray(data=[left_right, forward_back])
                )

    except KeyboardInterrupt:
        pass
    except serial.SerialException as error:
        node.get_logger().error(f"Seri port hatası: {error}")
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()