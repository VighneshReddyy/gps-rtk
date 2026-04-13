import rclpy
from rclpy.node import Node
from serial import Serial
import socket
import sys

class RtkBaseStation(Node):
    def __init__(self):
        super().__init__('rtk_base_station')

        self.declare_parameter('serial_port', '/dev/ttyACM0')
        self.declare_parameter('baud_rate', 115200)
        self.declare_parameter('tcp_port', 12345)

        serial_port = self.get_parameter('serial_port').value
        baud_rate = self.get_parameter('baud_rate').value
        tcp_port = self.get_parameter('tcp_port').value

        try:
            self.ser = Serial(serial_port, baud_rate, timeout=1)
        except Exception as e:
            self.get_logger().fatal(f"Serial open failed: {e}")
            sys.exit(1)

        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server.bind(('0.0.0.0', tcp_port))
        self.server.listen(1)

        self.get_logger().info(f"RTCM server listening on port {tcp_port}")
        self.client, addr = self.server.accept()
        self.get_logger().info(f"Rover connected from {addr}")

        self.stream_rtcm()

    def stream_rtcm(self):
        while rclpy.ok():
            try:
                data = self.ser.read(self.ser.in_waiting or 1)
                if data:
                    self.client.sendall(data)
            except Exception as e:
                self.get_logger().error(f"RTCM stream error: {e}")
                break

def main():
    rclpy.init()
    node = RtkBaseStation()
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()

