# src/sop_engine.py
import json
import time
import os
from datetime import datetime
from src.config import (
    REQUIRED_TOUCH_FRAMES, 
    MIN_WORK_DURATION, 
    HAND_OFF_TIMEOUT,
    MAX_STEP_IDLE_TIME 
)

class SOPEngine:
    def __init__(self, rules_path):
        with open(rules_path, 'r') as f:
            data = json.load(f)
            self.steps = data['steps']
            self.process_name = data['process_name']
            
        self.current_step_index = 0 
        self.is_completed = False
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.report_logs = []
        self.REPORT_FOLDER = "reports"
        
        # Biến theo dõi hành động
        self.step_start_clock = time.time() 
        
        # --- STATE MACHINE ---
        self.state = "WAITING_HAND" 
        self.consecutive_touch_frames = 0 
        self.start_work_time = 0          
        self.last_touch_time = 0    
        
        # Biến xử lý lỗi và TimeOut
        self.wait_start_time = time.time()  # Bắt đầu đếm giờ chờ
        self.error_timer = 0    
        
        # [NEW] Cờ để tránh ghi log lỗi liên tục (spam log)
        self.timeout_logged = False         # Đã ghi log timeout cho bước này chưa?
        self.last_wrong_obj_log = 0         # Thời điểm ghi log sai vật thể gần nhất

    def _log_event(self, result, error_type=None, duration=0.0, details=""):
        """
        Hàm chung để ghi lại mọi sự kiện vào báo cáo
        result: 'PASS' hoặc 'FAIL'
        error_type: 'TIMEOUT', 'WRONG_OBJECT', 'TOO_SHORT', v.v.
        """
        if self.current_step_index < len(self.steps):
            current_step = self.steps[self.current_step_index]
            step_id = current_step['step_id']
            target = current_step['target_object']
        else:
            step_id = "DONE"
            target = "NONE"

        log_entry = {
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "step_id": step_id,
            "target_object": target,
            "result": result,           
            "error_type": error_type,  
            "duration": round(duration, 2),
            "details": details
        }
        
        self.report_logs.append(log_entry)
        # In ra console để debug
        print(f"[LOG] {result} - {error_type if error_type else ''} - {details}")

    def update(self, current_interactions):
        if self.is_completed:
            return {"step_id": "DONE", "description": "HOAN THANH", "status": "COMPLETED", "timer_ratio": 0.0, "error": None}

        current_step = self.steps[self.current_step_index]
        target_label = current_step['target_object']
        now = time.time()

        # --- 1. CHECK LỖI SAI VẬT THỂ (WRONG OBJECT) ---
        wrong_interactions = [i['item_label'] for i in current_interactions if i['item_label'] != target_label]
        
        if wrong_interactions:
            # Logic: Chỉ ghi log sai vật thể mỗi 2 giây 1 lần để tránh spam file báo cáo
            if now - self.last_wrong_obj_log > 2.0:
                self._log_event(result="FAIL", error_type="WRONG_OBJECT", 
                                details=f"Touched: {wrong_interactions[0]}")
                self.last_wrong_obj_log = now

            self.state = "WAITING_HAND"
            self.consecutive_touch_frames = 0
            self.wait_start_time = now # Reset chờ để không bị Timeout oan
            
            return {
                "step_id": current_step['step_id'],
                "description": current_step['description'],
                "status": f"WRONG: {wrong_interactions[0]}",
                "timer_ratio": 0.0,
                "error": "WRONG_OBJECT"
            }

        # --- 2. HIỂN THỊ LỖI TẠM THỜI (TOO FAST) ---
        if (now - self.error_timer) < 2.0:
            return {
                "step_id": current_step['step_id'],
                "description": current_step['description'],
                "status": "FAIL: TOO FAST!",
                "timer_ratio": 0.0,
                "error": "TOO_SHORT"
            }

        # --- LOGIC CHÍNH ---
        is_being_touched = any(inter['item_label'] == target_label for inter in current_interactions)
        status_msg = f"WAITING HAND: {target_label}"
        timer_ratio = 0.0
        error_code = None

        # TRẠNG THÁI 1: CHỜ BẮT ĐẦU
        if self.state == "WAITING_HAND":
            idle_duration = now - self.wait_start_time
            
            if is_being_touched:
                self.consecutive_touch_frames += 1
                if self.consecutive_touch_frames >= REQUIRED_TOUCH_FRAMES:
                    self.state = "WORKING"
                    self.start_work_time = now - (REQUIRED_TOUCH_FRAMES * 0.03) 
                    self.last_touch_time = now
                    print(f"[SOP] START Step {current_step['step_id']}")
            else:
                self.consecutive_touch_frames = 0 
                
                # --- CHECK TIMEOUT ---
                if idle_duration > MAX_STEP_IDLE_TIME:
                    error_code = "TIMEOUT"
                    status_msg = f"TIMEOUT! ({idle_duration:.1f}s)"
                    timer_ratio = min(idle_duration / MAX_STEP_IDLE_TIME, 1.0)
                    
                    # [NEW] Ghi log Timeout (Chỉ ghi 1 lần duy nhất cho mỗi lần vượt ngưỡng)
                    if not self.timeout_logged:
                        self._log_event(result="FAIL", error_type="TIMEOUT", 
                                        duration=idle_duration, details="User inactive too long")
                        self.timeout_logged = True 
                else:
                    countdown = MAX_STEP_IDLE_TIME - idle_duration
                    status_msg = f"WAITING... ({countdown:.0f}s)"

        # TRẠNG THÁI 2: ĐANG LÀM VIỆC (WORKING)
        elif self.state == "WORKING":
            work_duration = self.last_touch_time - self.start_work_time
            
            if is_being_touched:
                self.last_touch_time = now
                status_msg = f"WORKING... ({work_duration:.1f}s)"
                timer_ratio = min(work_duration / MIN_WORK_DURATION, 1.0)
            else:
                idle_time = now - self.last_touch_time
                if idle_time > HAND_OFF_TIMEOUT:
                    if work_duration > MIN_WORK_DURATION:
                        # --- THÀNH CÔNG ---
                        self._complete_step(current_step, work_duration)
                        status_msg = "PASSED"
                    else:
                        # --- THẤT BẠI: LÀM QUÁ NHANH ---
                        self._log_event(result="FAIL", error_type="TOO_SHORT", 
                                        duration=work_duration, details="Released before min duration")
                        
                        self.state = "WAITING_HAND"
                        self.consecutive_touch_frames = 0
                        self.error_timer = now 
                        self.wait_start_time = now # Reset lại đồng hồ chờ
                        
                        return {
                            "step_id": current_step['step_id'],
                            "description": current_step['description'],
                            "status": "FAIL: TOO FAST!",
                            "timer_ratio": 0.0,
                            "error": "TOO_SHORT"
                        }
                else:
                    countdown = HAND_OFF_TIMEOUT - idle_time
                    status_msg = f"VERIFYING... ({countdown:.1f}s)"
                    timer_ratio = countdown / HAND_OFF_TIMEOUT

        return {
            "step_id": current_step['step_id'],
            "description": current_step['description'],
            "status": status_msg,
            "timer_ratio": timer_ratio,
            "error": error_code
        }

    def _complete_step(self, step_info, duration):
        # [NEW] Ghi log Thành công
        self._log_event(result="PASS", duration=duration, details="Step completed successfully")
        
        print(f"[SUCCESS] Step {step_info['step_id']} Done.")
        
        self.current_step_index += 1
        
        # Reset trạng thái
        self.state = "WAITING_HAND"
        self.consecutive_touch_frames = 0
        self.wait_start_time = time.time() # Reset đồng hồ Timeout cho bước mới
        self.timeout_logged = False        # Reset cờ log Timeout
        
        if self.current_step_index >= len(self.steps):
            self.is_completed = True
            self.save_report()

    def save_report(self):
        os.makedirs(self.REPORT_FOLDER, exist_ok=True)
        filename = f"report_{self.session_id}.json"
        full_path = os.path.join(self.REPORT_FOLDER, filename)
        
        final_data = {
            "session_id": self.session_id,
            "process_name": self.process_name,
            "date": datetime.now().strftime("%Y-%m-%d"),
            "total_steps_defined": len(self.steps),
            # Thống kê nhanh
            "summary_stats": {
                "total_pass": sum(1 for log in self.report_logs if log['result'] == 'PASS'),
                "total_fail": sum(1 for log in self.report_logs if log['result'] == 'FAIL')
            },
            "detailed_logs": self.report_logs
        }
        
        with open(full_path, 'w') as f:
            json.dump(final_data, f, indent=4)
        print(f"[SYSTEM] Report saved: {full_path}")