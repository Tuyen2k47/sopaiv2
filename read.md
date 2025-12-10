**Ultralytics (v8.3.232):**

- Vai trò: Bộ não chính. Chứa mô hình YOLOv8 để nhận diện vật thể.

- Tình trạng: Bản rất mới (v8.3), hỗ trợ tốt các tính năng tracking mới nhất.

**OpenCV-Python (v4.12.0.88):**

- Vai trò: Đôi mắt. Dùng để đọc Camera/Video và vẽ các khung hình chữ nhật, viết chữ lên màn hình.

**Lapx (v0.9.2):**

- Vai trò: Thuật toán phụ trợ. Đây là thư viện Toán học (Linear Assignment Problem) giúp cho thuật toán ByteTrack hoạt động mượt mà (không bị mất dấu ID khi các vật thể lướt qua nhau).

--------------------------
# src/config.py

# --- CẤU HÌNH MODEL ---
# Sử dụng model chuẩn của YOLO (sẽ tự tải về nếu chưa có)
MODEL_PATH = "yolo11m.pt" 

# Đường dẫn video (hoặc để số 0 nếu muốn test bằng Webcam laptop)
VIDEO_SOURCE = "data/ok.mp4" 
#VIDEO_SOURCE = 0  # Bật dòng này nếu muốn test bằng webcam trực tiếp "data/session_456.mp4"

# Cấu hình Tracking
TRACKER_CONFIG = "bytetrack.yaml"
CONF_THRESHOLD = 0.5  # Độ tin cậy

# --- [NEW] CẤU HÌNH MEDIAPIPE ---
MP_CONFIDENCE = 0.5  # Độ tin cậy tối thiểu của MediaPipe

# --- [NEW] CẤU HÌNH LOGIC SOP ---
#HOLDING_DURATION_THRESHOLD = 1.0  # Phải cầm giữ trong 2 giây mới tính là làm xong việc (tránh cầm lên rồi buông ngay)
GRAB_DISTANCE_THRESHOLD = 50      # Khoảng cách pixel giữa ngón tay và tâm vật để coi là "Cầm"

# --- MAPPING GIẢ LẬP CHO DEMO ---
# Model COCO có 80 class. Chúng ta map các vật dụng đời thường
# thành vật dụng công nghiệp để test logic.
# Tra cứu ID của COCO: 0: person, 39: bottle, 64: mouse, 67: cell phone, 77: scissors
TARGET_CLASSES = [64, 67] # Bottle, Mouse, Phone, Scissors

CLASS_MAP = {
    67: "tool_screwdriver", # Nhận diện điện thoại -> Coi là Tô vít
    64: "component_A",      # Nhận diện con chuột -> Coi là Linh kiện B
}

# Màu sắc hiển thị (BGR)
COLORS = {
    "tool_screwdriver": (0, 165, 255),
    "component_A": (255, 255, 0),
    "HAND_LEFT": (0, 255, 0),   # Màu cho khung xương tay trái
    "HAND_RIGHT": (255, 0, 255) # Màu cho khung xương tay phải
}

def get_color(label):
    return COLORS.get(label, (200, 200, 200))
--------------------------


        overlay_text = f"STEP: {sop_status['description']} | STATUS: {sop_status['status']}"
        cv2.rectangle(frame, (0, 0), (800, 60), (0, 0, 0), -1)
        cv2.putText(frame, overlay_text, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        
        # Thanh loading
        ratio = sop_status['timer_ratio']
        if ratio > 0:
            cv2.rectangle(frame, (20, 50), (20 + int(300*ratio), 55), (0, 255, 0), -1)

        cv2.imshow(window_name, frame)