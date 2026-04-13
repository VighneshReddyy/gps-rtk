#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from serial import Serial
import socket
import threading
import sys

RTCM_LOG = {1005, 1077, 1087, 1097, 1227}

class RTCMBase(Node):
    def __init__(self):
        super().__init__('rtcm_base')

        self.declare_parameter('serial_port', '/dev/ttyACM1')
        self.declare_parameter('baud', 38400)
        self.declare_parameter('tcp_port', 12345)

        port = self.get_parameter('serial_port').value
        baud = self.get_parameter('baud').value
        tcp_port = self.get_parameter('tcp_port').value

        try:
            self.ser = Serial(port, baud, timeout=1)
        except Exception as e:
            self.get_logger().fatal(f"Serial open failed: {e}")
            sys.exit(1)

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.bind(('', tcp_port))
        self.sock.listen(1)

        self.get_logger().info(f"RTCM server listening on port {tcp_port}")
        self.client, addr = self.sock.accept()
        self.get_logger().info(f"Rover connected from {addr}")

        threading.Thread(target=self.stream_rtcm, daemon=True).start()

    def stream_rtcm(self):
        buf = bytearray()

        while rclpy.ok():
            data = self.ser.read(1024)
            if not data:
                continue

            buf.extend(data)

            while len(buf) >= 6:
                if buf[0] != 0xD3:
                    buf.pop(0)
                    continue

                length = ((buf[1] & 0x03) << 8) | buf[2]
                frame_len = 3 + length + 3
                if len(buf) < frame_len:
                    break

                frame = buf[:frame_len]
                buf = buf[frame_len:]

                msg_id = ((frame[3] & 0x03) << 10) | (frame[4] << 2) | (frame[5] >> 6)
                if msg_id in RTCM_LOG:
                    self.get_logger().info(f"RTCM {msg_id} sent")

                try:
                    self.client.sendall(frame)
                except Exception as e:
                    self.get_logger().error(f"TCP send failed: {e}")
                    return

def main():
    rclpy.init()
    node = RTCMBase()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
