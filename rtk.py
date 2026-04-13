#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from serial import Serial
import socket, threading, sys

RTCM_LOG = {1005, 1077, 1087, 1097, 1227}

class RTCMBase(Node):
    def __init__(self):
        super().__init__('rtcm_base')

        self.declare_parameter('serial_port','/dev/ttyACM1')
        self.declare_parameter('baud',115200)
        self.declare_parameter('tcp_port',12345)

        port=self.get_parameter('serial_port').value
        baud=self.get_parameter('baud').value
        tcp_port=self.get_parameter('tcp_port').value

        try:
            self.ser=Serial(port,baud,timeout=1)
        except Exception as e:
            self.get_logger().fatal(str(e));sys.exit(1)

        self.client=None
        self.sock=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
        self.sock.bind(('127.0.0.1',tcp_port))
        self.sock.listen(1)

        self.get_logger().info(f"RTCM base listening on 127.0.0.1:{tcp_port}")

        threading.Thread(target=self.accept_client,daemon=True).start()
        threading.Thread(target=self.stream_rtcm,daemon=True).start()

    def accept_client(self):
        self.client,addr=self.sock.accept()
        self.get_logger().info(f"Rover connected from {addr}")

    def stream_rtcm(self):
        buf=bytearray()
        while rclpy.ok():
            if not self.client: continue
            data=self.ser.read(1024)
            if not data: continue
            buf.extend(data)
            while len(buf)>=6:
                if buf[0]!=0xD3:
                    buf.pop(0);continue
                length=((buf[1]&0x03)<<8)|buf[2]
                frame_len=3+length+3
                if len(buf)<frame_len: break
                frame=buf[:frame_len];buf=buf[frame_len:]
                try:
                    self.client.sendall(frame)
                except Exception:
                    self.client=None

def main():
    rclpy.init()
    rclpy.spin(RTCMBase())
    rclpy.shutdown()

if __name__=='__main__':
    main()
