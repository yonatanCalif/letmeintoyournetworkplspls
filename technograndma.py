import socket
import threading
import struct
import cv2
import numpy as np
import mss
from pynput.keyboard import KeyCode, Controller as KController
from pynput.mouse import Button, Controller as MController

keyboard = KController()
mouse = MController()

STREAM_WIDTH = 1280
STREAM_HEIGHT = 720


def start_video_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('0.0.0.0', 1730))
    server.listen(1)
    print("Video server listening on port 1730...")

    while True:
        conn, addr = server.accept()
        print(f"Video connection from {addr}")
        with mss.mss() as sct:
         #
            monitor = sct.monitors[1]
            try:
                while True:
                    img = np.array(sct.grab(monitor))
                    img = cv2.resize(img, (STREAM_WIDTH, STREAM_HEIGHT))

                    img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)

                    _, buffer = cv2.imencode('.jpg', img, [int(cv2.IMWRITE_JPEG_QUALITY), 65])

                    data = buffer.tobytes()
                    message = struct.pack("Q", len(data)) + data
                    conn.sendall(message)
            except Exception as e:
                print(f"Video stream closed: {e}")
        conn.close()


def start_input_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('0.0.0.0', 1729))
    server.listen(1)
    print("Input server listening on port 1729...")

    while True:
        conn, addr = server.accept()
        print(f"Input connection from {addr}")
        buffer = ""
        try:
            while True:
                data = conn.recv(1024)
                if not data: break
                buffer += data.decode()
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    process_input(line.strip())
        except Exception as e:
            print(f"Input stream closed: {e}")
        conn.close()


def process_input(line):
    if not line: return
    parts = line.split(" ")
    cmd = parts[0]

    try:
        if cmd == "K_PRESS":
            keyboard.press(KeyCode.from_vk(int(parts[1])))
        elif cmd == "K_RELEASE":
            keyboard.release(KeyCode.from_vk(int(parts[1])))
        elif cmd == "M_CLICK":
            click_x, click_y, btn = int(parts[1]), int(parts[2]), parts[3]

            with mss.mss() as sct:
                real_w, real_h = sct.monitors[1]['width'], sct.monitors[1]['height']
                mapped_x = int(click_x * (real_w / STREAM_WIDTH))
                mapped_y = int(click_y * (real_h / STREAM_HEIGHT))

                mouse.position = (sct.monitors[1]['left'] + mapped_x, sct.monitors[1]['top'] + mapped_y)
                mouse.click(Button.left if btn == "left" else Button.right)
    except Exception as e:
        print(f"Error processing command {line}: {e}")


if __name__ == "__main__":
    threading.Thread(target=start_video_server, daemon=True).start()
    start_input_server()