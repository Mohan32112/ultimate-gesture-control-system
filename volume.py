import cv2
import numpy as np
import mediapipe as mp
import pyautogui
import time

from math import hypot
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

# ================= AUDIO SETUP (FULLY FIXED) ================= #

try:
    # Primary method
    devices = AudioUtilities.GetSpeakers()

    interface = devices.Activate(
        IAudioEndpointVolume._iid_,
        CLSCTX_ALL,
        None
    )

except:
    # Fallback method for some Windows setups
    devices = AudioUtilities.GetAllDevices()

    speaker = None

    for device in devices:
        try:
            if "Speaker" in device.FriendlyName or "Speakers" in device.FriendlyName:
                speaker = device
                break
        except:
            pass

    interface = speaker._ctl.QueryInterface(IAudioEndpointVolume)

# Audio volume object
volume = cast(interface, POINTER(IAudioEndpointVolume))

# Volume range
vol_range = volume.GetVolumeRange()

min_vol = vol_range[0]
max_vol = vol_range[1]

# ================= HAND TRACKING ================= #

mp_hands = mp.solutions.hands

hands = mp_hands.Hands(
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)

mp_draw = mp.solutions.drawing_utils

# ================= CAMERA ================= #

cap = cv2.VideoCapture(0)

# Screen size for mouse control
screen_w, screen_h = pyautogui.size()

# FPS calculation
pTime = 0

print("🖐️ Ultimate Gesture Control System Started")

# ================= MAIN LOOP ================= #

while True:

    success, frame = cap.read()

    if not success:
        break

    # Mirror effect
    frame = cv2.flip(frame, 1)

    h, w, _ = frame.shape

    # Convert to RGB
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    # Process hand
    results = hands.process(rgb)

    lm_list = []

    if results.multi_hand_landmarks:

        for handLms in results.multi_hand_landmarks:

            # Get landmarks
            for id, lm in enumerate(handLms.landmark):

                cx = int(lm.x * w)
                cy = int(lm.y * h)

                lm_list.append((cx, cy))

            # Draw hand landmarks
            mp_draw.draw_landmarks(
                frame,
                handLms,
                mp_hands.HAND_CONNECTIONS
            )

        if len(lm_list) > 0:

            # ================= LANDMARKS ================= #

            # Index finger tip
            x1, y1 = lm_list[8]

            # Thumb tip
            x2, y2 = lm_list[4]

            # Distance between fingers
            length = hypot(x2 - x1, y2 - y1)

            # Draw gesture points
            cv2.circle(frame, (x1, y1), 10, (0, 255, 0), -1)
            cv2.circle(frame, (x2, y2), 10, (0, 255, 0), -1)

            cv2.line(frame, (x1, y1), (x2, y2), (255, 0, 0), 3)

            # ================= 1. VOLUME CONTROL ================= #

            vol = np.interp(
                length,
                [20, 200],
                [min_vol, max_vol]
            )

            volume.SetMasterVolumeLevel(vol, None)

            # Volume percentage
            vol_percent = np.interp(length, [20, 200], [0, 100])

            # Volume bar
            vol_bar = np.interp(length, [20, 200], [400, 150])

            cv2.rectangle(frame, (50, 150), (85, 400), (0, 255, 0), 3)

            cv2.rectangle(
                frame,
                (50, int(vol_bar)),
                (85, 400),
                (0, 255, 0),
                -1
            )

            cv2.putText(
                frame,
                f'{int(vol_percent)}%',
                (40, 450),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (255, 255, 255),
                2
            )

            cv2.putText(
                frame,
                "Volume Control",
                (10, 100),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 0),
                2
            )

            # ================= 2. MOUSE CONTROL ================= #

            mouse_x = np.interp(x1, [0, w], [0, screen_w])
            mouse_y = np.interp(y1, [0, h], [0, screen_h])

            pyautogui.moveTo(screen_w - mouse_x, mouse_y)

            cv2.putText(
                frame,
                "Mouse Control",
                (10, 140),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (255, 0, 0),
                2
            )

            # ================= 3. CLICK GESTURE ================= #

            if length < 30:

                pyautogui.click()

                cv2.putText(
                    frame,
                    "CLICK",
                    (10, 180),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1,
                    (0, 0, 255),
                    2
                )

                time.sleep(0.3)

            # ================= 4. PLAY / PAUSE ================= #

            if len(lm_list) > 12:

                index_up = lm_list[8][1] < lm_list[6][1]
                middle_up = lm_list[12][1] < lm_list[10][1]

                if index_up and middle_up:

                    pyautogui.press("playpause")

                    cv2.putText(
                        frame,
                        "Play / Pause",
                        (10, 220),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        1,
                        (255, 0, 255),
                        2
                    )

                    time.sleep(0.5)

    # ================= FPS DISPLAY ================= #

    cTime = time.time()

    fps = 1 / (cTime - pTime)

    pTime = cTime

    cv2.putText(
        frame,
        f'FPS: {int(fps)}',
        (10, 50),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0, 255, 255),
        2
    )

    # ================= DISPLAY WINDOW ================= #

    cv2.imshow(
        "Ultimate Gesture Control System",
        frame
    )

    # Exit key
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# ================= CLEANUP ================= #

cap.release()
cv2.destroyAllWindows()