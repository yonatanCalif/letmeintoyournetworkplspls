import socket
import struct
import cv2
import numpy as np
from pynput import keyboard

TARGET_IP = '127.0.0.1'
input_socket = None
pressed_keys = set()


def connect_input():
    global input_socket
    input_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    input_socket.connect((TARGET_IP, 1729))
    print("Input connection established!")


def send_cmd(cmd):
    if input_socket:
        try:
            input_socket.sendall((cmd + "\n").encode())
        except Exception as e:
            print(f"Command drop: {e}")


def get_vk(key):
    if hasattr(key, 'vk') and key.vk is not None: return key.vk
    if hasattr(key, 'value') and hasattr(key.value, 'vk') and key.value.vk is not None: return key.value.vk
    if hasattr(key, 'char') and key.char is not None: return ord(key.char.upper())
    return -1


def on_press(key):
    if key in pressed_keys: return
    pressed_keys.add(key)
    vk = get_vk(key)
    if vk != -1: send_cmd(f"K_PRESS {vk}")


def on_release(key):
    try:
        pressed_keys.remove(key)
    except KeyError:
        pass
    vk = get_vk(key)
    if vk != -1: send_cmd(f"K_RELEASE {vk}")


def mouse_events(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN:
        send_cmd(f"M_CLICK {x} {y} left")
    elif event == cv2.EVENT_RBUTTONDOWN:
        send_cmd(f"M_CLICK {x} {y} right")


def start_video_viewer():
    video_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    video_socket.connect((TARGET_IP, 1730))
    print("Video feed connected!")

    cv2.namedWindow("Remote Desktop")
    cv2.setMouseCallback("Remote Desktop", mouse_events)

    data = b""
    payload_size = struct.calcsize("Q")

    try:
        while True:
            while len(data) < payload_size:
                packet = video_socket.recv(4 * 1024)
                if not packet: return
                data += packet

            packed_msg_size = data[:payload_size]
            data = data[payload_size:]
            msg_size = struct.unpack("Q", packed_msg_size)[0]

            while len(data) < msg_size:
                data += video_socket.recv(4 * 1024)

            frame_data = data[:msg_size]
            data = data[msg_size:]

            img_array = np.frombuffer(frame_data, dtype=np.uint8)
            frame = cv2.imdecode(img_array, cv2.IMREAD_COLOR)

            if frame is not None:
                cv2.imshow("Remote Desktop", frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
    except Exception as e:
        print(f"Viewer stopped: {e}")
    finally:
        cv2.destroyAllWindows()
        video_socket.close()


if __name__ == "__main__":
    connect_input()

    listener = keyboard.Listener(on_press=on_press, on_release=on_release)
    listener.start()

    start_video_viewer()