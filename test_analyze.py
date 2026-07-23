import cv2
import numpy as np
import os
import sys

# add path to modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from modules.utils import analyze_proctoring

def test():
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    _, buffer = cv2.imencode('.jpg', img)
    res = analyze_proctoring(buffer.tobytes())
    print("Blank image:", res)

if __name__ == '__main__':
    test()
