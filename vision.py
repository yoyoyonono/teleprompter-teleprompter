# based on the opencv example and also code from here
# https://github.com/manish-9245/Facial-Emotion-Recognition-using-OpenCV-and-Deepface/blob/main/emotion.py

import os
import queue
import subprocess
import threading
import time

import cv2 as cv
from deepface import DeepFace


cascade_path = cv.data.haarcascades + "haarcascade_frontalface_default.xml"
PUBLISH_INTERVAL = 1.0 / 20.0
PUBLISH_WIDTH = 320
JPEG_QUALITY = 62
DETECT_EVERY = 3
PROC_W, PROC_H = 256, 192
STATS = bool(os.environ.get("VISION_STATS"))


def _put_latest(target, item):
    try:
        target.put_nowait(item)
    except queue.Full:
        try:
            target.get_nowait()
        except queue.Empty:
            pass
        try:
            target.put_nowait(item)
        except queue.Full:
            pass


def _publish_frame(frame_queue, frame, emotion):
    preview = frame
    if preview.shape[1] > PUBLISH_WIDTH:
        scale = PUBLISH_WIDTH / preview.shape[1]
        preview = cv.resize(preview, (PUBLISH_WIDTH, int(preview.shape[0] * scale)))
    ok, buf = cv.imencode('.jpg', preview, [int(cv.IMWRITE_JPEG_QUALITY), JPEG_QUALITY])
    if ok:
        _put_latest(frame_queue, (buf.tobytes(), emotion))


def recognizer_thread(camera_ready=None, frame_queue=None):
    face_cascade = cv.CascadeClassifier(cascade_path)

    cap = cv.VideoCapture(0)
    if not cap.isOpened():
        print("Cannot open camera")
        exit()

    cap.set(cv.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv.CAP_PROP_FPS, 30)
    # Without this the camera halves its frame rate in low light.
    subprocess.run(
        ["v4l2-ctl", "-d", "/dev/video0", "-c", "exposure_dynamic_framerate=0"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )

    if camera_ready is not None:
        camera_ready.set()
    else:
        print('camera online')

    emotion_queue = queue.Queue(maxsize=1)
    emotion_state = {"value": ""}

    def emotion_worker():
        while True:
            face = emotion_queue.get()
            try:
                result = DeepFace.analyze(
                    face,
                    actions=['emotion'],
                    enforce_detection=False,
                    detector_backend='skip',
                )
                emotion_state["value"] = result[0]['dominant_emotion']
            except Exception as exc:
                print(f"emotion analysis failed: {exc}")

    threading.Thread(target=emotion_worker, daemon=True).start()

    frame_count = 0
    next_publish = 0.0
    last_faces = ()
    sx = sy = 1.0
    stats_start = time.time()
    stats_frames = 0
    stats_published = 0
    while True:
        frame_count += 1
        ret, frame = cap.read()

        if not ret:
            print("Can't receive frame (stream end?). Exiting ...")
            break

        if frame_count % DETECT_EVERY == 0:
            small = cv.resize(frame, (PROC_W, PROC_H))
            gray = cv.cvtColor(small, cv.COLOR_BGR2GRAY)
            sx = frame.shape[1] / PROC_W
            sy = frame.shape[0] / PROC_H
            last_faces = face_cascade.detectMultiScale(
                gray, scaleFactor=1.3, minNeighbors=5, minSize=(30, 30)
            )

        emotion = emotion_state["value"]

        for (x, y, w, h) in last_faces:
            fx, fy, fw, fh = int(x * sx), int(y * sy), int(w * sx), int(h * sy)
            cv.rectangle(frame, (fx, fy), (fx + fw, fy + fh), (255, 0, 0), 2)
            if frame_count % 30 == 0:
                face_roi = small[y:y + h, x:x + w]
                if face_roi.size != 0:
                    _put_latest(emotion_queue, cv.resize(face_roi, (64, 64)))

            cv.putText(frame, emotion, (fx, max(fy - 10, 20)), cv.FONT_HERSHEY_COMPLEX, 1.2, (255, 255, 255), 2)

        now = time.time()
        if frame_queue is not None and now >= next_publish:
            _publish_frame(frame_queue, frame, emotion)
            next_publish += PUBLISH_INTERVAL
            if next_publish < now:
                next_publish = now + PUBLISH_INTERVAL
            stats_published += 1

        cv.imshow('frame', frame)

        stats_frames += 1
        if STATS and now - stats_start >= 5.0:
            elapsed = now - stats_start
            print(
                f"vision: capture {stats_frames / elapsed:.1f} fps, "
                f"publish {stats_published / elapsed:.1f} fps"
            )
            stats_start = now
            stats_frames = 0
            stats_published = 0

        if cv.waitKey(1) == ord('q'):
            break

    cap.release()
    cv.destroyAllWindows()
