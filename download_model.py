"""Fetch the official versioned MediaPipe model atomically during setup."""
from pathlib import Path
import urllib.request

URL = 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task'


def main():
    target = Path(__file__).resolve().parent / 'models' / 'hand_landmarker.task'
    target.parent.mkdir(exist_ok=True)
    if target.exists():
        print('Model already available.')
        return
    temp = target.with_suffix('.download')
    try:
        with urllib.request.urlopen(URL, timeout=60) as response, temp.open('wb') as output:
            while chunk := response.read(1024 * 1024):
                output.write(chunk)
        if temp.stat().st_size < 1_000_000:
            raise RuntimeError('Downloaded model is unexpectedly small.')
        temp.replace(target)
        print('Hand landmark model downloaded.')
    finally:
        temp.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
