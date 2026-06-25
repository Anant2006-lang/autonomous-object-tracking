import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32MultiArray
from geometry_msgs.msg import Twist


class MotionController(Node):
    def __init__(self):
        super().__init__('motion_controller')
        self.subscription = self.create_subscription(
            Float32MultiArray,
            '/ball_detection',
            self.detection_callback,
            10
        )
        self.cmd_pub = self.create_publisher(
            Twist,
            '/model/tracker_bot/cmd_vel',   # matches tracker_bot's diff-drive topic
            10
        )

        # ── Tuning parameters ──────────────────────────────────────────
        self.angular_kp   = 1.2     # proportional turn-speed gain
        self.linear_speed = 0.3     # forward speed (m/s)

        # Robot stops when ball occupies this many pixels in the frame.
        # A 0.2 m radius ball at ~0.5 m distance fills roughly 8 000 px²
        # on a 640×480 feed — start conservative and tune down if needed.
        self.stop_area    = 8000    # FIX: was 1 px² → robot never stopped

        self.last_seen_time = self.get_clock().now()

        # Stop the robot if the ball disappears for > 0.5 s
        self.create_timer(0.1, self.check_lost)

        self.get_logger().info('MotionController started')

    def detection_callback(self, msg):
        x_offset = msg.data[0]   # -1.0 (left) … +1.0 (right)
        area     = msg.data[1]   # pixel area of ball bounding rect

        twist = Twist()

        if area > 200:
            self.last_seen_time = self.get_clock().now()

            # Turn toward ball (negative because image-x is opposite to robot-yaw)
            twist.angular.z = -self.angular_kp * x_offset

            if area < self.stop_area:
                twist.linear.x = -self.linear_speed
            else:
                twist.linear.x = 0.0
                self.get_logger().info('Close to ball — holding position')

            self.get_logger().info(
                f'offset:{x_offset:.2f}  area:{area:.0f}  '
                f'lin:{twist.linear.x:.2f}  ang:{twist.angular.z:.2f}'
            )
        else:
            # Ball not detected — hold still; check_lost() will handle timeout
            twist.linear.x  = 0.0
            twist.angular.z = 0.0

        self.cmd_pub.publish(twist)

    def check_lost(self):
        elapsed = (self.get_clock().now() - self.last_seen_time).nanoseconds / 1e9
        if elapsed > 0.5:
            self.cmd_pub.publish(Twist())   # zero velocity
            self.get_logger().warn('Ball lost — stopping', throttle_duration_sec=2.0)


def main(args=None):
    rclpy.init(args=args)
    node = MotionController()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()