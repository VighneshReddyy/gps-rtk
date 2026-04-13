import rclpy
from rclpy.node import Node
from sensor_msgs.msg import NavSatFix
from std_msgs.msg import UInt8
from serial import Serial
from pyubx2 import UBXReader
import socket
import threading
import sys

class RtkRover(Node):
    def __init__(self):
        super().__init__('rtk_rover')

        self.declare_parameter('serial_port', '/dev/ttyACM1')
        self.declare_parameter('baud_rate', 115200)
        self.declare_parameter('base_ip', '10.0.0.100')
        self.declare_parameter('tcp_port', 12345)
        self.declare_parameter('topic_name', '/fix')

        serial_port = self.get_parameter('serial_port').value
        baud_rate = self.get_parameter('baud_rate').value
        base_ip = self.get_parameter('base_ip').value
        tcp_port = self.get_parameter('tcp_port').value
        topic_name = self.get_parameter('topic_name').value

        try:
            self.ser = Serial(serial_port, baud_rate, timeout=1)
        except Exception as e:
            self.get_logger().fatal(f"Serial open failed: {e}")
            sys.exit(1)

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.connect((base_ip, tcp_port))

        self.fix_pub = self.create_publisher(NavSatFix, topic_name, 10)
        self.rtk_pub = self.create_publisher(UInt8, '/rtk_status', 10)

    def rtcm_thread(self):
        while rclpy.ok():
            try:
                data = self.sock.recv(1024)
                if data:
                    self.ser.write(data)
            except Exception:
                break

    def gps_thread(self):
        ubr = UBXReader(self.ser)
        while rclpy.ok():
            try:
                _, msg = ubr.read()
                if not msg or msg.identity != "NAV-PVT":
                    continue

                fix = NavSatFix()
                fix.header.stamp = self.get_clock().now().to_msg()
                fix.header.frame_id = "gps_link"
                fix.latitude = msg.lat / 1e7
                fix.longitude = msg.lon / 1e7
                fix.altitude = msg.hMSL / 1000.0
                fix.position_covariance_type = NavSatFix.COVARIANCE_TYPE_APPROXIMATED
                self.fix_pub.publish(fix)

                status = UInt8()
                if msg.fixType < 3:
                    status.data = 0
                elif msg.carrSoln == 2:
                    status.data = 3
                elif msg.carrSoln == 1:
                    status.data = 2
                else:
                    status.data = 1

                self.rtk_pub.publish(status)

            except Exception:
                pass

def main():
    rclpy.init()
    node = RtkRover()

    threading.Thread(target=node.rtcm_thread, daemon=True).start()
    threading.Thread(target=node.gps_thread, daemon=True).start()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass

    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()

