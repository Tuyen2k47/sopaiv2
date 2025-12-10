# src/config.py
MODEL_PATH = "best.pt" 
VIDEO_SOURCE = "data/loi2.mp4" 

# Cấu hình Tracking
TRACKER_CONFIG = "bytetrack.yaml"
CONF_THRESHOLD = 0.5  # Độ tin cậy

# CẤU HÌNH MEDIAPIPE    
MP_CONFIDENCE = 0.5     
TARGET_CLASSES = [0, 1, 2, 3] 
REQUIRED_TOUCH_FRAMES = 10
MIN_WORK_DURATION = 1.0
HAND_OFF_TIMEOUT = 2.0
MAX_STEP_IDLE_TIME = 15.0

CLASS_MAP = {
    0: "step1",
    1: "step2",
    2: "step3",
    3: "step4"
}
