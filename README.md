# GPS RTK (Real-Time Kinematics) ROS 2 Package

## Overview

This repository implements a complete **RTK-GPS pipeline** using ROS 2, enabling high-precision positioning by streaming RTCM correction data from a base station to a rover.

It includes:

* A **Base Station node** that reads RTCM data from a GNSS receiver and streams it over TCP
* A **Rover node** that receives corrections and publishes corrected GPS data
* Utilities for **RTCM parsing, logging, and UBX decoding**

The system is designed for robotics applications requiring centimeter-level localization accuracy.

---

## Architecture

```
GNSS Base Receiver
        │
   (Serial RTCM)
        │
   Base Node (TCP Server)
        │
   ───────── Network ─────────
        │
   Rover Node (TCP Client)
        │
   GNSS Rover Receiver
        │
   ROS 2 Topics (/fix, /rtk_status)
```

---

## Features

* RTCM streaming over TCP sockets
* ROS 2 integration using `rclpy`
* UBX protocol parsing using `pyubx2`
* Real-time GPS fix publishing (`sensor_msgs/NavSatFix`)
* RTK status classification (No Fix, Float, Fix)
* Multi-threaded data handling for GPS and RTCM streams
* Logging of key RTCM message types (1005, 1077, 1087, etc.)

---

## Repository Structure

```
GPS_RTK/
├── base.py          # Basic RTK base station TCP streamer
├── rtcm.py          # Advanced RTCM parser + TCP server
├── rtk.py           # Alternative base implementation (loopback TCP)
├── rover.py         # RTK rover node (RTCM client + GPS publisher)
├── gps_rtkk.py      # RTCM parsing with logging support
├── gps_rtcmm.py     # Additional RTCM handling utilities
```

---

## Dependencies

* ROS 2 (Humble or later)
* Python 3.8+
* `rclpy`
* `pyserial`
* `pyubx2`
* `sensor_msgs`
* `std_msgs`

Install Python dependencies:

```bash
pip install pyserial pyubx2
```

---

## Base Station Node

Reads RTCM corrections from a GNSS module over serial and streams them via TCP.

### Parameters

* `serial_port` (default: `/dev/ttyACM0`)
* `baud_rate` (default: `115200`)
* `tcp_port` (default: `12345`)

### Run

```bash
python3 base.py
```

---

## RTCM Base (Advanced)

Includes RTCM frame parsing and message filtering.

### Features

* Frame synchronization (0xD3)
* RTCM message ID extraction
* Selective logging of key messages

### Run

```bash
python3 rtcm.py
```

---

## Rover Node

Receives RTCM corrections and injects them into the GNSS receiver while publishing GPS data.

### Published Topics

* `/fix` → `sensor_msgs/NavSatFix`
* `/rtk_status` → `std_msgs/UInt8`

### RTK Status Values

* `0` → No Fix
* `1` → GPS Fix
* `2` → RTK Float
* `3` → RTK Fixed

### Parameters

* `serial_port` (default: `/dev/ttyACM1`)
* `baud_rate` (default: `115200`)
* `base_ip` (Base station IP)
* `tcp_port` (default: `12345`)
* `topic_name` (default: `/fix`)

### Run

```bash
python3 rover.py
```

---

## Data Flow

1. Base GNSS outputs RTCM messages via serial
2. Base node streams RTCM over TCP
3. Rover receives RTCM and forwards to GNSS module
4. GNSS applies corrections and outputs high-precision data
5. Rover publishes corrected GPS data to ROS 2

---

## Notes

* Ensure both base and rover systems are on the same network
* Serial ports must match your GNSS hardware configuration
* RTCM message availability depends on GNSS module capabilities
* Use a fixed base station position for best RTK performance

---

## Use Cases

* Autonomous robots
* Outdoor navigation systems
* Precision agriculture
* Surveying and mapping
* SLAM with GPS fusion

---

## Future Improvements

* NTRIP client/server integration
* ROS 2 launch file support
* Multi-rover support
* Error handling and reconnection logic
* Visualization tools for RTK status

---

## Reference

Code structure and implementation derived from the provided project files .
