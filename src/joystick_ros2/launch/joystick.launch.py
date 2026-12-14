from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    device = LaunchConfiguration('device')
    joy_topic = LaunchConfiguration('joy_topic')

    return LaunchDescription([
        DeclareLaunchArgument('device', default_value='/dev/input/js0'),
        DeclareLaunchArgument('joy_topic', default_value='joy'),

        Node(
            package='joystick_ros2',
            executable='joystick_publisher',
            name='joystick_publisher',
            output='screen',
            parameters=[{
                'device': device,
                'topic': joy_topic,
                'rate': 10.0,
                'deadzone': 0.05,
            }],
        ),
        Node(
            package='joystick_ros2',
            executable='joystick_reader',
            name='joystick_reader',
            output='screen',
            parameters=[{
                'joy_topic': joy_topic,
                'print_raw': False,
            }],
        ),
    ])
