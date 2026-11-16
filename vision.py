# based on the opencv example and also code from here
# https://github.com/manish-9245/Facial-Emotion-Recognition-using-OpenCV-and-Deepface/blob/main/emotion.py

import numpy as np
import cv2 as cv
from deepface import DeepFace
from tts import *
import multiprocessing
from multiprocessing import Value
import ctypes


cascade_path = cv.data.haarcascades + "haarcascade_frontalface_default.xml"
def recognizer_thread(emotion_val):
    face_cascade = cv.CascadeClassifier(cascade_path)

    cap = cv.VideoCapture(0)
    if not cap.isOpened():
        print("Cannot open camera")
        exit()

    speak('camera online')

    frame_count = 0
    current_emotion: str = ""
    PROC_W, PROC_H = 320, 240
    while True:
        frame_count += 1
        ret, frame = cap.read()

        if not ret:
            print("Can't receive frame (stream end?). Exiting ...")
            break

        small = cv.resize(frame, (PROC_W, PROC_H))
        gray = cv.cvtColor(small, cv.COLOR_BGR2GRAY)
        sx = frame.shape[1] / PROC_W
        sy = frame.shape[0] / PROC_H

        faces = face_cascade.detectMultiScale(gray, scaleFactor=1.3, minNeighbors=5, minSize=(30, 30))

        for (x, y, w, h) in faces:
            fx, fy, fw, fh = int(x * sx), int(y * sy), int(w * sx), int(h * sy)
            cv.rectangle(frame, (fx, fy), (fx + fw, fy + fh), (255, 0, 0), 2)
            face_roi = small[y:y + h, x:x + w]
            if frame_count % 10 == 0 and face_roi.size != 0:
                result = DeepFace.analyze(
                    cv.resize(face_roi, (64, 64)),
                    actions=['emotion'],
                    enforce_detection=False,
                    detector_backend='skip',
                )
                current_emotion = result[0]['dominant_emotion']

            with emotion_val.get_lock():
                emotion_val.raw = current_emotion.encode().ljust(32, b'\x00')

            cv.putText(frame, current_emotion, (fx, max(fy - 10, 20)), cv.FONT_HERSHEY_COMPLEX, 1.2, (255, 255, 255), 2)

        cv.imshow('frame', frame)

        if cv.waitKey(1) == ord('q'):
            break

    cap.release()
    cv.destroyAllWindows()
