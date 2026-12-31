import cv2
import config
import os
from PIL import Image, ImageTk


def init_camera():

    cap = cv2.VideoCapture(0)

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAM_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAM_HEIGHT)

    if not cap.isOpened():
        print("Error: Camera could not be opened.")
        return None

    return cap


def load_image(path):

    if not os.path.exists(path):
        print(f"Error: Image at {path} not found.")
        return None

    img = Image.open(path)

    img = img.resize(
        (config.WINDOW_W, config.WINDOW_H),
        Image.Resampling.LANCZOS
    )

    return ImageTk.PhotoImage(img)


def load_gif(path, height_ratio):

    if not os.path.exists(path):
        print(f"Error: GIF not found: {path}")
        return []

    img = Image.open(path)

    frames = []

    for i in range(img.n_frames):

        img.seek(i)

        frame = img.convert("RGBA")

        new_h = int(config.WINDOW_H * height_ratio)
        new_w = int(frame.width * (new_h / frame.height))

        frame = frame.resize(
            (new_w, new_h),
            Image.Resampling.LANCZOS
        )

        frames.append(ImageTk.PhotoImage(frame))

    return frames