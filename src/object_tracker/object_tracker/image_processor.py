import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import Float32MultiArray
from cv_bridge import CvBridge
import cv2
import numpy as np


class ImageProcessor(Node):
    def __init__(self):
        super().__init__('image_processor')
        self.bridge = CvBridge()
        self.subscription = self.create_subscription(
            Image,
            '/camera',
            self.image_callback,
            10
        )
        # Publishes [x_offset, area] to motion_controller
        self.ball_pub = self.create_publisher(Float32MultiArray, '/ball_detection', 10)
        self.image_pub = self.create_publisher(Image, '/camera_processed', 10)
        self.image_width = 640
        self.get_logger().info('ImageProcessor started')

    def image_callback(self, msg):
        self.get_logger().info("Image received")
        frame01 = self.bridge.imgmsg_to_cv2(msg, desired_encoding='rgb8')
        frame = cv2.cvtColor(frame01, cv2.COLOR_RGB2BGR)
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        # Two HSV ranges cover the full red hue wrap-around
        lower_red1 = np.array([0,   120, 70])
        upper_red1 = np.array([10,  255, 255])
        lower_red2 = np.array([170, 120, 70])
        upper_red2 = np.array([180, 255, 255])

        mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
        mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
        mask  = cv2.bitwise_or(mask1, mask2)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        detection_msg = Float32MultiArray()

        if contours:
            largest = max(contours, key=cv2.contourArea)
            area = cv2.contourArea(largest)
            if area > 200:
                x, y, w, h = cv2.boundingRect(largest)
                cx = x + w // 2
                cy = y + h // 2
                x_offset = (cx - self.image_width / 2) / (self.image_width / 2)
                detection_msg.data = [float(x_offset), float(area)]

                # Draw on frame for the processed-image topic (viewable in rqt)
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                cv2.circle(frame, (cx, cy), 5, (0, 255, 0), -1)
                cv2.putText(
                    frame,
                    f'offset:{x_offset:.2f} area:{area:.0f}',
                    (x, y - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2
                )
            else:
                detection_msg.data = [0.0, 0.0]
        else:
            detection_msg.data = [0.0, 0.0]

        self.ball_pub.publish(detection_msg)

        # Publish annotated frame so you can inspect it with:
        #   ros2 run rqt_image_view rqt_image_view /camera_processed
        # DO NOT use cv2.imshow() here — it fights with Gazebo's OpenGL
        # context and causes the simulation to flicker / crash.
        processed_msg = self.bridge.cv2_to_imgmsg(
            cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), encoding='rgb8'
        )
        self.image_pub.publish(processed_msg)
        cv2.imshow("camera feed", frame)
        cv2.waitKey(1)


def main(args=None):
    rclpy.init(args=args)
    node = ImageProcessor()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()