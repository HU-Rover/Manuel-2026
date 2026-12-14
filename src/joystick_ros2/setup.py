import os
from glob import glob

from setuptools import setup

package_name = 'joystick_ros2'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='TODO',
    maintainer_email='you@example.com',
    description='Joystick verisini okuyup ROS 2 topic\'ine yayınlayan node\'lar',
    license='TODO',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'joystick_publisher = joystick_ros2.joystick_publisher:main',
            'joystick_reader = joystick_ros2.joystick_reader:main',
            'joystick_subscriber = joystick_ros2.joystick_subscriber:main',
            'joystick_serial = joystick_ros2.joystick_serial:main',
        ],
    },
)
