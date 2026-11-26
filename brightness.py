"""Touchless Brightness: local camera processing and selected-monitor control."""
import argparse
from pathlib import Path
import sys
import time

from control import Controller, gesture_ratio

ROOT = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--camera', type=int, default=0)
    parser.add_argument('--display', type=int, default=0)
    parser.add_argument('--demo', action='store_true', help='Preview without changing brightness')
    parser.add_argument('--list-displays', action='store_true')
    parser.add_argument('--self-test', action='store_true', help='Check model inference without camera or display access')
    parser.add_argument('--min', dest='minimum', type=int, default=10)
    parser.add_argument('--max', dest='maximum', type=int, default=100)
    parser.add_argument('--closed', type=float, default=0.15, help='Closed pinch / palm ratio')
    parser.add_argument('--open', dest='opened', type=float, default=1.5, help='Open pinch / palm ratio')
    parser.add_argument('--keep-brightness', action='store_true')
    args = parser.parse_args()
    if not 1 <= args.minimum < args.maximum <= 100:
        parser.error('Require 1 <= min < max <= 100')
    if not 0 <= args.closed < args.opened or not args.opened < float('inf'):
        parser.error('Require finite 0 <= closed < open')
    if args.camera < 0 or args.display < 0:
        parser.error('Camera and display indices must be nonnegative')
    return args


def run(args):
    import cv2
    import mediapipe as mp
    from mediapipe.tasks import python
    from mediapipe.tasks.python import vision

    if args.list_displays:
        import screen_brightness_control as sbc
        for index, name in enumerate(sbc.list_monitors()):
            print(f'{index}: {name}')
        return
    model = ROOT / 'models' / 'hand_landmarker.task'
    if not model.exists():
        raise RuntimeError('Model missing. Run setup.ps1 first.')

    if args.self_test:
        import numpy as np
        options = vision.HandLandmarkerOptions(
            base_options=python.BaseOptions(model_asset_path=str(model)),
            running_mode=vision.RunningMode.VIDEO, num_hands=1)
        with vision.HandLandmarker.create_from_options(options) as detector:
            result = detector.detect_for_video(mp.Image(
                image_format=mp.ImageFormat.SRGB,
                data=np.zeros((240, 320, 3), dtype=np.uint8)), 1)
            if result.hand_landmarks:
                raise RuntimeError('Unexpected hand detected in blank test image.')
        print('Native imports and model inference passed.')
        return

    original = None
    if not args.demo:
        try:
            import screen_brightness_control as sbc
            original = sbc.get_brightness(display=args.display)[0]
        except Exception as exc:
            raise RuntimeError('Cannot read selected display. Try --list-displays or --demo. ' + str(exc)) from exc

    controller = Controller(args.minimum, args.maximum, args.closed, args.opened)
    cap = cv2.VideoCapture(args.camera)
    detector = None
    changed = False
    paused = True
    error = ''
    window = 'Touchless Brightness'
    try:
        if not cap.isOpened():
            raise RuntimeError('Camera unavailable. Close other camera apps or try --camera 1.')
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 960)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 540)
        detector = vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(
            base_options=python.BaseOptions(model_asset_path=str(model)),
            running_mode=vision.RunningMode.VIDEO, num_hands=1,
            min_hand_detection_confidence=0.7, min_hand_presence_confidence=0.7,
            min_tracking_confidence=0.7))
        cv2.namedWindow(window)
        previous = time.monotonic()
        timestamp = -1
        fps = 0.0
        value = original if original is not None else 50
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                raise RuntimeError('Camera stopped delivering frames. Reconnect it and restart.')
            frame = cv2.flip(frame, 1)
            height, width = frame.shape[:2]
            now = time.monotonic()
            fps = fps * 0.9 + 0.1 / max(now - previous, 0.001)
            previous = now
            timestamp = max(timestamp + 1, int(now * 1000))
            result = detector.detect_for_video(mp.Image(
                image_format=mp.ImageFormat.SRGB,
                data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)), timestamp)
            tracking = False
            if result.hand_landmarks:
                points = result.hand_landmarks[0]
                ratio = gesture_ratio(points, width, height)
                tracking = ratio is not None
                for point in points:
                    cv2.circle(frame, (int(point.x * width), int(point.y * height)), 4, (130, 240, 140), -1)
                p1, p2 = [(int(points[i].x * width), int(points[i].y * height)) for i in (4, 8)]
                cv2.line(frame, p1, p2, (255, 220, 90), 3)
                if tracking and not paused:
                    value = controller.update(ratio)
                    if not args.demo and controller.due(value, now):
                        try:
                            changed = True
                            sbc.set_brightness(value, display=args.display)
                            controller.mark_sent(value, now)
                        except Exception as exc:
                            print(f'Brightness control failed: {exc}', file=sys.stderr)
                            error = 'Display write failed. SPACE to retry; Q to exit.'
                            paused = True
            if not tracking or paused:
                controller.reset()

            status = 'PAUSED' if paused else ('TRACKING' if tracking else 'SHOW ONE HAND')
            mode = 'DEMO' if args.demo else f'DISPLAY {args.display}'
            cv2.rectangle(frame, (0, 0), (width, 110), (28, 24, 22), -1)
            cv2.putText(frame, 'TOUCHLESS / BRIGHTNESS', (20, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (245, 245, 245), 2)
            cv2.putText(frame, f'{mode}  |  {status}  |  Target {value}%  |  {fps:.0f} FPS',
                        (20, 65), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (130, 240, 140), 1)
            cv2.rectangle(frame, (20, 83), (width - 20, 96), (70, 65, 60), -1)
            cv2.rectangle(frame, (20, 83), (20 + int((width - 40) * value / 100), 96), (130, 240, 140), -1)
            cv2.rectangle(frame, (0, height - 55), (width, height), (28, 24, 22), -1)
            cv2.putText(frame, error or 'Pinch thumb + index: dim / spread: brighten', (15, height - 32),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (240, 240, 240), 1)
            cv2.putText(frame, 'SPACE: start/pause   Q / ESC: quit', (15, height - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (240, 240, 240), 1)
            cv2.imshow(window, frame)
            key = cv2.waitKey(1) & 0xff
            if key in (ord('q'), 27) or cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE) < 1:
                break
            if key == 32:
                paused = not paused
                error = ''
                controller.reset()
    finally:
        cap.release()
        cv2.destroyAllWindows()
        try:
            if detector:
                detector.close()
        finally:
            if changed and original is not None and not args.keep_brightness:
                try:
                    sbc.set_brightness(original, display=args.display)
                except Exception as exc:
                    print(f'Could not restore brightness: {exc}', file=sys.stderr)


if __name__ == '__main__':
    try:
        run(arguments())
    except KeyboardInterrupt:
        pass
    except Exception as exc:
        print(f'Error: {exc}', file=sys.stderr)
        sys.exit(1)
