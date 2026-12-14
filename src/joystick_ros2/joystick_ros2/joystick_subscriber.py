#!/usr/bin/env python3
"""Simple subscriber that listens to /joy and prints axis and button data."""
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Joy


class JoystickSubscriber(Node):

    def __init__(self):
        super().__init__('joystick_subscriber')

        self.declare_parameter('topic', 'joy')
        topic = self.get_parameter('topic').value

        self.subscription = self.create_subscription(Joy, topic, self.callback, 10)
        self.last_buttons = []

        self.get_logger().info(f'Listening on /{topic}...')

    def callback(self, msg: Joy):
        # Axes: range -1.0 to 1.0
        axes = ', '.join(f'{i}:{a:+.2f}' for i, a in enumerate(msg.axes))
        self.get_logger().info(f'Axes -> {axes}', throttle_duration_sec=0.5)

        # Buttons: only log when pressed / released
        for i, b in enumerate(msg.buttons):
            prev = self.last_buttons[i] if i < len(self.last_buttons) else 0
            if b != prev:
                state = 'pressed' if b else 'released'
                self.get_logger().info(f'Button {i} {state}')
        self.last_buttons = list(msg.buttons)


def main(args=None):
    rclpy.init(args=args)
    node = JoystickSubscriber()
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
