# src/ui_drawer.py
import cv2
import numpy as np

class UIDrawer:
    def __init__(self):
        # Màu sắc (BGR)
        self.COLOR_BG = (30, 30, 30)
        self.COLOR_ACTIVE = (0, 255, 255)  # Vàng
        self.COLOR_DONE = (0, 255, 0)      # Xanh lá
        self.COLOR_WAIT = (100, 100, 100)  # Xám
        self.COLOR_TEXT = (255, 255, 255)

    def draw_transparent_rect(self, img, x, y, w, h, color, alpha=0.6):
        """Vẽ hình chữ nhật trong suốt làm nền"""
        overlay = img.copy()
        cv2.rectangle(overlay, (x, y), (x+w, y+h), color, -1)
        cv2.addWeighted(overlay, alpha, img, 1 - alpha, 0, img)

    def draw_corner_rect(self, img, bbox, color, thickness=2, length=20):
        """Vẽ 4 góc thay vì vẽ cả hình chữ nhật"""
        x1, y1, x2, y2 = bbox
        # Top-Left
        cv2.line(img, (x1, y1), (x1 + length, y1), color, thickness)
        cv2.line(img, (x1, y1), (x1, y1 + length), color, thickness)
        # Top-Right
        cv2.line(img, (x2, y1), (x2 - length, y1), color, thickness)
        cv2.line(img, (x2, y1), (x2, y1 + length), color, thickness)
        # Bottom-Left
        cv2.line(img, (x1, y2), (x1 + length, y2), color, thickness)
        cv2.line(img, (x1, y2), (x1, y2 - length), color, thickness)
        # Bottom-Right
        cv2.line(img, (x2, y2), (x2 - length, y2), color, thickness)
        cv2.line(img, (x2, y2), (x2, y2 - length), color, thickness)

    def draw_sidebar(self, img, steps, current_step_idx, sop_status):
        h, w, _ = img.shape
        panel_w = 250
        
        error_type = sop_status.get('error')
        bg_color = (0, 0, 0)
        title_color = self.COLOR_ACTIVE
        
        # [UPDATE] Thêm case cho TIMEOUT
        if error_type == "WRONG_OBJECT":
            bg_color = (0, 0, 150) # Đỏ
            title_color = (0, 0, 255)
        elif error_type == "TOO_SHORT":
            bg_color = (0, 100, 150) # Cam
            title_color = (0, 165, 255)
        elif error_type == "TIMEOUT":
            bg_color = (128, 0, 128) # Tím (Purple) báo quá giờ
            title_color = (255, 0, 255)

        # Vẽ nền sidebar
        self.draw_transparent_rect(img, w - panel_w, 0, panel_w, h, bg_color, 0.6)
        
        # Tiêu đề
        cv2.putText(img, "SOP MONITOR", (w - panel_w + 20, 40), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, title_color, 2)
        
        # Vẽ từng bước
        start_y = 100
        for i, step in enumerate(steps):
            color = self.COLOR_WAIT
            icon = "[ ]"
            
            if i < current_step_idx:
                color = self.COLOR_DONE
                icon = "[v]" # Đã xong
            elif i == current_step_idx:
                color = self.COLOR_ACTIVE
                if error_type:
                    color = (0, 0, 255) # Đỏ nếu có lỗi
                icon = ">>>" # Đang làm
                
                # Vẽ thanh tiến trình nhỏ dưới bước đang làm
                ratio = sop_status['timer_ratio']
                if ratio > 0:
                    bar_w = int((panel_w - 40) * ratio)
                    cv2.rectangle(img, (w - panel_w + 20, start_y + 10), 
                                 (w - panel_w + 20 + bar_w, start_y + 15), color, -1)

            text = f"{icon} {step['description']}"
            cv2.putText(img, text, (w - panel_w + 20, start_y), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 1)
            start_y += 50

        # Trạng thái tổng
        status_text = sop_status['status']
        cv2.putText(img, status_text, (w - panel_w + 20, h - 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 255), 1)

