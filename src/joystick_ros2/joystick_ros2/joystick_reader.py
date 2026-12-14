#!/usr/bin/env python3
"""Listens to /joy, prints the data and publishes Twist on cmd_vel."""
import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from sensor_msgs.msg import Joy


class JoystickReader(Node):

    def __init__(self):
        super().__init__('joystick_reader')

        # Parameters (axis/button indices depend on the joystick)
        self.declare_parameter('joy_topic', 'joy')
        self.declare_parameter('cmd_vel_topic', 'cmd_vel')
        self.declare_parameter('linear_axis', 1)    # left stick up/down
        self.declare_parameter('angular_axis', 0)   # left stick left/right
        self.declare_parameter('enable_button', 0)  # e.g. A / X button
        self.declare_parameter('linear_scale', 0.5)
        self.declare_parameter('angular_scale', 1.0)
        self.declare_parameter('print_raw', True)

        joy_topic = self.get_parameter('joy_topic').value
        cmd_topic = self.get_parameter('cmd_vel_topic').value

        self.sub = self.create_subscription(Joy, joy_topic, self.joy_callback, 10)
        self.cmd_pub = self.create_publisher(Twist, cmd_topic, 10)

        self.get_logger().info(f'Listening on /{joy_topic}, publishing on /{cmd_topic}...')

    def joy_callback(self, msg: Joy):
        if self.get_parameter('print_raw').value:
            axes = ', '.join(f'{a:+.2f}' for a in msg.axes)
            buttons = ''.join(str(b) for b in msg.buttons)
            self.get_logger().info(f'Axes: [{axes}] | Buttons: {buttons}')

        lin_ax = self.get_parameter('linear_axis').value
        ang_ax = self.get_parameter('angular_axis').value
        en_btn = self.get_parameter('enable_button').value

        # Index check (joysticks have different numbers of axes/buttons)
        if max(lin_ax, ang_ax) >= len(msg.axes) or en_btn >= len(msg.buttons):
            self.get_logger().warn('Axis/button index is invalid for this joystick.',
                                   throttle_duration_sec=2.0)
            return

        # Send velocity while enable button is held, otherwise send zero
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
