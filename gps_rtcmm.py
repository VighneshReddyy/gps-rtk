#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import NavSatFix
from serial import Serial
from pyubx2 import UBXReader
import socket
import threading
import sys

class RTKRover(Node):
    def __init__(self):
        super().__init__('rtk_rover')

        self.declare_parameter('serial_port', '/dev/ttyACM0')
        self.declare_parameter('baud', 38400)
        self.declare_parameter('base_ip', '192.168.245.71')
        self.declare_parameter('base_port', 12345)
        self.declare_parameter('topic', '/fix')

        port = self.get_parameter('serial_port').value
        baud = self.get_parameter('baud').value
        ip = self.get_parameter('base_ip').value
        tcp_port = self.get_parameter('base_port').value
        topic = self.get_parameter('topic').value

        try:
            self.ser = Serial(port, baud, timeout=1)
        except Exception as e:
            self.get_logger().fatal(f"Serial open failed: {e}")
            sys.exit(1)

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.connect((ip, tcp_port))
        self.get_logger().info("Connected to RTCM base")

        self.pub = self.create_publisher(NavSatFix, topic, 10)

        threading.Thread(target=self.recv_rtcm, daemon=True).start()
        threading.Thread(target=self.read_gps, daemon=True).start()

    def recv_rtcm(self):
        while rclpy.ok():
            try:
                data = self.sock.recv(1024)
                if data:
                    self.ser.write(data)
            except Exception:
                return

    def read_gps(self):
        ubr = UBXReader(self.ser)
        while rclpy.ok():
            try:
                _, msg = ubr.read()
                if msg and msg.identity == 'NAV-PVT':
                    fix = NavSatFix()
                    fix.latitude = msg.lat / 1e7
                    fix.longitude = msg.lon / 1e7
                    fix.altitude = msg.hMSL / 1000.0
                    fix.position_covariance_type = NavSatFix.COVARIANCE_TYPE_APPROXIMATED
                    self.pub.publish(fix)
            except Exception:
                continue

def main():
    rclpy.init()
    node = RTKRover()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
