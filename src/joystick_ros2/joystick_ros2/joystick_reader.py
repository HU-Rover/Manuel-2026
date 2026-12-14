#!/usr/bin/env python3
"""/joy topic'ini dinler, veriyi yazdırır ve cmd_vel'e Twist yayınlar."""
import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from sensor_msgs.msg import Joy


class JoystickReader(Node):

    def __init__(self):
        super().__init__('joystick_reader')

        # Parametreler (eksen/buton indeksleri joystick'e göre değişir)
        self.declare_parameter('joy_topic', 'joy')
        self.declare_parameter('cmd_vel_topic', 'cmd_vel')
        self.declare_parameter('linear_axis', 1)    # sol çubuk yukarı/aşağı
        self.declare_parameter('angular_axis', 0)   # sol çubuk sağ/sol
        self.declare_parameter('enable_button', 0)  # örn. A / X butonu
        self.declare_parameter('linear_scale', 0.5)
        self.declare_parameter('angular_scale', 1.0)
        self.declare_parameter('print_raw', True)

        joy_topic = self.get_parameter('joy_topic').value
        cmd_topic = self.get_parameter('cmd_vel_topic').value

        self.sub = self.create_subscription(Joy, joy_topic, self.joy_callback, 10)
        self.cmd_pub = self.create_publisher(Twist, cmd_topic, 10)

        self.get_logger().info(f'/{joy_topic} dinleniyor, /{cmd_topic} yayınlanıyor...')

    def joy_callback(self, msg: Joy):
        if self.get_parameter('print_raw').value:
            axes = ', '.join(f'{a:+.2f}' for a in msg.axes)
            buttons = ''.join(str(b) for b in msg.buttons)
            self.get_logger().info(f'Eksenler: [{axes}] | Butonlar: {buttons}')

        lin_ax = self.get_parameter('linear_axis').value
        ang_ax = self.get_parameter('angular_axis').value
        en_btn = self.get_parameter('enable_button').value

        # İndeks kontrolü (farklı joystickler farklı sayıda eksen/buton içerir)
        if max(lin_ax, ang_ax) >= len(msg.axes) or en_btn >= len(msg.buttons):
            self.get_logger().warn('Eksen/buton indeksi bu joystick için geçersiz.',
                                   throttle_duration_sec=2.0)
            return

        # Enable butonu basılıyken hız komutu gönder, değilse sıfır gönder
        twist = Twist()
        if msg.buttons[en_btn]:
            twist.linear.x = msg.axes[lin_ax] * self.get_parameter('linear_scale').value
            twist.angular.z = msg.axes[ang_ax] * self.get_parameter('angular_scale').value
        self.cmd_pub.publish(twist)


def main(args=None):
    rclpy.init(args=args)
    node = JoystickReader()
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
