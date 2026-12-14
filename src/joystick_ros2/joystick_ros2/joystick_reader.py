#!/usr/bin/env python3
"""Listens to /joy and publishes Twist on cmd_vel at a fixed rate."""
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
        self.declare_parameter('linear_axis', 1)    # Extreme 3D Pro: stick forward/back
        self.declare_parameter('angular_axis', 0)   # Extreme 3D Pro: stick left/right
        self.declare_parameter('enable_button', 0)  # Extreme 3D Pro: trigger
        self.declare_parameter('linear_scale', 0.5)
        self.declare_parameter('angular_scale', 1.0)
        self.declare_parameter('print_raw', True)
        self.declare_parameter('rate', 10.0)        # Hz, cmd_vel publish rate
        self.declare_parameter('timeout', 0.5)      # s, stop if no /joy for this long

        joy_topic = self.get_parameter('joy_topic').value
        cmd_topic = self.get_parameter('cmd_vel_topic').value
        rate = self.get_parameter('rate').value

        self.last_msg = None
        self.last_msg_time = None

        self.sub = self.create_subscription(Joy, joy_topic, self.joy_callback, 10)
        self.cmd_pub = self.create_publisher(Twist, cmd_topic, 10)
        self.timer = self.create_timer(1.0 / rate, self.publish_cmd)

        self.get_logger().info(
            f'Listening on /{joy_topic}, publishing on /{cmd_topic} at {rate:.0f} Hz...')

    def joy_callback(self, msg: Joy):
        # Only store the latest message, publishing is done by the timer
        self.last_msg = msg
        self.last_msg_time = self.get_clock().now()

        if self.get_parameter('print_raw').value:
            axes = ', '.join(f'{a:+.2f}' for a in msg.axes)
            buttons = ''.join(str(b) for b in msg.buttons)
            self.get_logger().info(f'Axes: [{axes}] | Buttons: {buttons}')

    def publish_cmd(self):
        # Always publish at a fixed rate; zero unless input is fresh and enabled
        self.cmd_pub.publish(self.compute_twist())

    def compute_twist(self) -> Twist:
        twist = Twist()
        msg = self.last_msg

        if msg is None:
            return twist

        # Safety: stop if /joy messages stopped arriving (e.g. joystick unplugged)
        age = (self.get_clock().now() - self.last_msg_time).nanoseconds / 1e9
        if age > self.get_parameter('timeout').value:
            self.get_logger().warn('No /joy data, sending zero velocity.',
                                   throttle_duration_sec=2.0)
            return twist

        lin_ax = self.get_parameter('linear_axis').value
        ang_ax = self.get_parameter('angular_axis').value
        en_btn = self.get_parameter('enable_button').value

        # Index check (joysticks have different numbers of axes/buttons)
        if max(lin_ax, ang_ax) >= len(msg.axes) or en_btn >= len(msg.buttons):
            self.get_logger().warn('Axis/button index is invalid for this joystick.',
                                   throttle_duration_sec=2.0)
            return twist

        # Send velocity while enable button is held, otherwise zero
        if msg.buttons[en_btn]:
            twist.linear.x = msg.axes[lin_ax] * self.get_parameter('linear_scale').value
            twist.angular.z = msg.axes[ang_ax] * self.get_parameter('angular_scale').value
        return twist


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
