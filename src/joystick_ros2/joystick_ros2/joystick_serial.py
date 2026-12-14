#!/usr/bin/env python3
"""Reads 3 axes from /joy and sends them to the STM over serial as '<fff'."""
import struct

import rclpy
import serial
from rclpy.node import Node
from sensor_msgs.msg import Joy

# Packet format: 3 little-endian float32 values (f1, f2, f3) = 12 bytes
PACKET_FORMAT = '<fff'


class JoystickSerial(Node):

    def __init__(self):
        super().__init__('joystick_serial')

        self.declare_parameter('joy_topic', 'joy')
        self.declare_parameter('port', '/dev/ttyUSB0')
        self.declare_parameter('baud', 115200)
        self.declare_parameter('axes', [0, 1, 2])   # f1, f2, f3 (Extreme 3D Pro: X, Y, twist)
        self.declare_parameter('rate', 10.0)        # Hz
        self.declare_parameter('timeout', 0.5)      # s, send zeros if no /joy for this long

        joy_topic = self.get_parameter('joy_topic').value
        self.port = self.get_parameter('port').value
        self.baud = self.get_parameter('baud').value
        self.axes = list(self.get_parameter('axes').value)
        rate = self.get_parameter('rate').value

        if len(self.axes) != 3:
            raise ValueError('Parameter "axes" must contain exactly 3 indices.')

        self.last_msg = None
        self.last_msg_time = None
        self.ser = None

        self.sub = self.create_subscription(Joy, joy_topic, self.joy_callback, 10)
        self.open_serial()
        self.timer = self.create_timer(1.0 / rate, self.send)

        self.get_logger().info(
            f'Sending axes {self.axes} from /{joy_topic} to {self.port} at {rate:.0f} Hz')

    def open_serial(self):
        try:
            self.ser = serial.Serial(self.port, self.baud, timeout=0, write_timeout=0.1)
            self.get_logger().info(f'Serial port opened: {self.port} @ {self.baud}')
        except serial.SerialException as e:
            self.ser = None
            self.get_logger().warn(f'Could not open serial port ({e}), retrying...',
                                   throttle_duration_sec=2.0)

    def joy_callback(self, msg: Joy):
        self.last_msg = msg
        self.last_msg_time = self.get_clock().now()

    def get_values(self):
        # Safety: zeros until fresh /joy data arrives
        if self.last_msg is None:
            return 0.0, 0.0, 0.0

        age = (self.get_clock().now() - self.last_msg_time).nanoseconds / 1e9
        if age > self.get_parameter('timeout').value:
            self.get_logger().warn('No /joy data, sending zeros.', throttle_duration_sec=2.0)
            return 0.0, 0.0, 0.0

        axes = self.last_msg.axes
        if max(self.axes) >= len(axes):
            self.get_logger().warn('Axis index is invalid for this joystick.',
                                   throttle_duration_sec=2.0)
            return 0.0, 0.0, 0.0

        return tuple(float(axes[i]) for i in self.axes)

    def send(self):
        if self.ser is None:
            self.open_serial()
            return

        f1, f2, f3 = self.get_values()
        packet = struct.pack(PACKET_FORMAT, f1, f2, f3)

        try:
            self.ser.write(packet)
        except (serial.SerialException, OSError) as e:
            self.get_logger().error(f'Serial write failed ({e}), reconnecting...')
            self.ser.close()
            self.ser = None
            return

        self.get_logger().info(f'Sent f1={f1:+.2f} f2={f2:+.2f} f3={f3:+.2f}')

    def destroy_node(self):
        if self.ser is not None:
            self.ser.close()
            self.ser = None
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = JoystickSerial()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
