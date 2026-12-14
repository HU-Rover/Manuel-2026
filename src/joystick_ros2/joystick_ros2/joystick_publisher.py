#!/usr/bin/env python3
"""Joystick'i /dev/input/jsX üzerinden okuyup sensor_msgs/Joy olarak yayınlar."""
import os
import select
import struct

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Joy

# Linux joystick olay formatı: zaman(uint32), değer(int16), tip(uint8), numara(uint8)
JS_EVENT_FMT = 'IhBB'
JS_EVENT_SIZE = struct.calcsize(JS_EVENT_FMT)
JS_EVENT_BUTTON = 0x01
JS_EVENT_AXIS = 0x02
JS_EVENT_INIT = 0x80


class JoystickPublisher(Node):

    def __init__(self):
        super().__init__('joystick_publisher')

        self.declare_parameter('device', '/dev/input/js0')
        self.declare_parameter('topic', 'joy')
        self.declare_parameter('rate', 50.0)       # Hz
        self.declare_parameter('deadzone', 0.05)

        self.device = self.get_parameter('device').value
        topic = self.get_parameter('topic').value
        rate = self.get_parameter('rate').value
        self.deadzone = self.get_parameter('deadzone').value

        self.pub = self.create_publisher(Joy, topic, 10)

        self.axes = []
        self.buttons = []
        self.fd = None
        self.open_device()

        self.timer = self.create_timer(1.0 / rate, self.update)
        self.get_logger().info(f"{self.device} okunuyor, /{topic} topic'ine yayınlanıyor")

    def open_device(self):
        try:
            self.fd = os.open(self.device, os.O_RDONLY | os.O_NONBLOCK)
            self.get_logger().info(f'Joystick açıldı: {self.device}')
        except OSError as e:
            self.fd = None
            self.get_logger().warn(f'Joystick açılamadı ({e}), tekrar denenecek...',
                                   throttle_duration_sec=2.0)

    def read_events(self):
        while True:
            r, _, _ = select.select([self.fd], [], [], 0)
            if not r:
                break
            data = os.read(self.fd, JS_EVENT_SIZE)
            if len(data) < JS_EVENT_SIZE:
                # Aygıt okunabilir görünüp veri vermiyorsa bağlantı kopmuştur
                raise OSError('joystick bağlantısı koptu')
            _, value, ev_type, number = struct.unpack(JS_EVENT_FMT, data)
            ev_type &= ~JS_EVENT_INIT

            if ev_type == JS_EVENT_AXIS:
                while len(self.axes) <= number:
                    self.axes.append(0.0)
                v = value / 32767.0
                if abs(v) < self.deadzone:
                    v = 0.0
                # ROS kuralı: yukarı/sol pozitif olsun diye işareti ters çevir
                self.axes[number] = -max(-1.0, min(1.0, v))
            elif ev_type == JS_EVENT_BUTTON:
                while len(self.buttons) <= number:
                    self.buttons.append(0)
                self.buttons[number] = 1 if value else 0

    def update(self):
        if self.fd is None:
            self.open_device()
            return
        try:
            self.read_events()
        except OSError:
            self.get_logger().error('Joystick bağlantısı koptu!')
            os.close(self.fd)
            self.fd = None
            self.axes, self.buttons = [], []
            return

        msg = Joy()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'joy'
        msg.axes = list(self.axes)
        msg.buttons = list(self.buttons)
        self.pub.publish(msg)

    def destroy_node(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = JoystickPublisher()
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
