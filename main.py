# main.py
import cv2
from src.config import MODEL_PATH, VIDEO_SOURCE
from src.vision_engine import VisionEngine
from src.sop_engine import SOPEngine
from src.interaction import InteractionEngine 
from src.ui_drawer import UIDrawer
ui = UIDrawer()

def main():
    vision = VisionEngine(MODEL_PATH)
    sop_engine = SOPEngine("data/sop_rulesv3.json")
    inter_engine = InteractionEngine() 
    
    window_name = "SOP AI Supervisor"
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    current_target_label = sop_engine.steps[sop_engine.current_step_index]['target_object']
    for frame, objects, hands in vision.process_stream(VIDEO_SOURCE):
        relevant_objects = [obj for obj in objects if obj['label'] == current_target_label]
        # 1. TÍNH TOÁN TƯƠNG TÁC (TAY vs VẬT)
        # Output: Danh sách các vật đang bị cầm
        active_interactions = inter_engine.process(relevant_objects, hands)

        # 2. KIỂM TRA QUY TRÌNH SOP
        # Truyền danh sách interaction thay vì raw objects
        sop_status = sop_engine.update(active_interactions)
        
        if sop_status['step_id'] != "DONE":
            if not sop_engine.is_completed:
                current_target_label = sop_engine.steps[sop_engine.current_step_index]['target_object']
        # --- VẼ GIAO DIỆN ---
        # A. Vẽ Bounding Box Vật thể
        # 1. Vẽ vật thể (Corner Box)
        for obj in relevant_objects:
            is_active = any(i['item_label'] == obj['label'] for i in active_interactions)
            color = (0, 0, 255) if is_active else (255, 255, 0) # Đỏ nếu cầm, Vàng nếu chưa
            ui.draw_corner_rect(frame, obj['bbox'], color, thickness=2)
            cv2.putText(frame, obj['label'], (obj['bbox'][0], obj['bbox'][1]-10), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)

        # 2. Vẽ Sidebar chứa thông tin SOP
        ui.draw_sidebar(frame, sop_engine.steps, sop_engine.current_step_index, sop_status)
        
        cv2.imshow(window_name, frame)

        # B. Vẽ Tay & Điểm kẹp (Visual debug)
        for hand in hands:
            # Vẽ điểm kẹp (giữa ngón cái và trỏ)
            p1 = hand['thumb_tip']
            p2 = hand['index_tip']
            cx, cy = (p1[0]+p2[0])//2, (p1[1]+p2[1])//2
            cv2.circle(frame, (cx, cy), 5, (0, 0, 255), -1) # Chấm đỏ thể hiện điểm thao tác

        # C. Hiển thị thông tin SOP

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cv2.destroyAllWindows()
    if not sop_engine.is_completed:
        sop_engine.save_report()

if __name__ == "__main__":
    main()