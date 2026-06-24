import os
from launch import LaunchDescription
from launch.actions import ExecuteProcess, TimerAction
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    pkg_share = get_package_share_directory('object_tracker')
    world_file = os.path.join(pkg_share, 'worlds', 'tracking_world.sdf')

    # ROS 2 Humble ships with Gazebo Fortress — command is 'ign gazebo -r'
    # (Gazebo Harmonic / Garden use 'gz sim -r' instead)
    gazebo = ExecuteProcess(
        cmd=['ign', 'gazebo', '-r', world_file],
        output='screen'
    )

    # Bridge Ignition topics ↔ ROS 2 topics
    # Install if missing: sudo apt install ros-humble-ros-gz-bridge
    ros_gz_bridge = TimerAction(
        period=3.0,
        actions=[
            Node(
                package='ros_gz_bridge',
                executable='parameter_bridge',
                name='ros_gz_bridge',
                output='screen',
                arguments=[
                    # Camera: Ignition → ROS
                    '/camera@sensor_msgs/msg/Image[ignition.msgs.Image',
                    # cmd_vel: ROS → Ignition
                    '/model/tracker_bot/cmd_vel@geometry_msgs/msg/Twist]ignition.msgs.Twist',
                ],
            )
        ]
    )

    # Delay ROS nodes until Gazebo + bridge are ready
    image_processor_node = TimerAction(
        period=6.0,
        actions=[
            Node(
                package='object_tracker',
                executable='image_processor',
                name='image_processor',
                output='screen',
            )
        ]
    )

    motion_controller_node = TimerAction(
        period=6.0,
        actions=[
            Node(
                package='object_tracker',
                executable='motion_controller',
                name='motion_controller',
                output='screen',
            )
        ]
    )

    return LaunchDescription([
        gazebo,
        ros_gz_bridge,
        image_processor_node,
        motion_controller_node,
    ])