import glfw
import OpenGL.GL as gl
import imgui
from imgui.integrations.glfw import GlfwRenderer
import threading
import time
import cv2

# 你的自定义模块
import myserial as s
import trans
import camera as c

# ===================== 线程安全的全局变量（使用锁保护） =====================
data_lock = threading.Lock()

# 五指角度数据 [roll, bend, pitch]
fingers = [
    [0.0, 0.0, 0.0],  # 0 食指
    [0.0, 0.0, 0.0],  # 1 中指
    [0.0, 0.0, 0.0],  # 2 无名指
    [0.0, 0.0, 0.0],  # 3 小指
    [0.0, 0.0, 0.0]   # 4 拇指
]

# 功能开关
enable_gesture = False
enable_send = False

# 线程运行标记
gesture_running = False
send_running = False

# 串口对象
serial1 = s.SerialPort()

# ===================== 循环发送线程（安全、带延时、防重复） =====================
def loop_send_thread():
    global send_running
    if send_running:
        return

    send_running = True
    print("[发送线程] 已启动")

    try:
        while not s.stop_thread_event.is_set():
            # 关闭发送则退出线程
            if not enable_send:
                break

            # 线程安全读取角度数据
            with data_lock:
                current_fingers = [row.copy() for row in fingers]

            # 循环发送五指数据
            for i in range(5):
                roll, bend, pitch = current_fingers[i]
                try:
                    if i == 4:
                        # 拇指格式
                        servo_data = trans.angle_to_servo(i, roll, bend, pitch)
                        send_content = f'finger:{servo_data[0]}:{servo_data[1]}:{servo_data[2]}:{servo_data[3]}:0\n'
                    else:
                        # 四指格式
                        servo_data = trans.angle_to_servo(i, roll, bend, pitch)
                        send_content = f'finger:{servo_data[0]}:{servo_data[1]}:{servo_data[2]}:{servo_data[3]}\n'

                    serial1.sendData(send_content)
                except Exception as e:
                    print(f"[发送错误] 手指{i}: {e}")

            # 必须加延时！防止串口发送过快卡死
            time.sleep(0.05)

    finally:
        send_running = False
        print("[发送线程] 已停止")

# ===================== 手势识别线程 =====================
def hands_track_thread():
    global gesture_running
    if gesture_running:
        return

    gesture_running = True
    print("[手势线程] 已启动")
    c.init()

    try:
        while not s.stop_thread_event.is_set():
            if not enable_gesture:
                break

            # 获取手部参数
            params, frame = c.get_hand_params(draw=True)

            if params and len(params) >= 5:
                with data_lock:
                    for i in range(5):
                        p = params[i]
                        fingers[i][0] = p[1]  # roll
                        fingers[i][1] = p[2]  # bend
                        fingers[i][2] = p[3]  # pitch

            # 显示画面
            if frame is not None:
                cv2.imshow("手势识别", frame)
                if cv2.waitKey(1) & 0xFF == 27:
                    break

    except Exception as e:
        print(f"[手势错误] {e}")
    finally:
        c.release()
        cv2.destroyAllWindows()
        gesture_running = False
        print("[手势线程] 已停止")

# ===================== ImGui 控制面板 =====================
def menu():
    imgui.begin("Hand Controller")
    imgui.text_colored("Boda Hand System", 1.0, 0.0, 1.0, 1.0)
    imgui.separator()

    global enable_gesture, enable_send
    _, enable_gesture = imgui.checkbox("Enable Gesture Track", enable_gesture)
    _, enable_send = imgui.checkbox("Enable Serial Send", enable_send)

    imgui.separator()
    imgui.text("Manual Control (手动调节)")

    finger_names = ["Index", "Middle", "Ring", "Little", "Thumb"]

    with data_lock:
        for i, name in enumerate(finger_names):
            imgui.push_id(str(i))
            imgui.text(f"--- {name} ---")
            _, fingers[i][0] = imgui.slider_float(f"Roll##{i}", fingers[i][0], 0.0, 90.0)
            _, fingers[i][1] = imgui.slider_float(f"Bend##{i}", fingers[i][1], -30.0, 30.0)
            _, fingers[i][2] = imgui.slider_float(f"Pitch##{i}", fingers[i][2], 0.0, 90.0)
            imgui.pop_id()

    imgui.end()

# ===================== ImGui 主循环 =====================
def my_imgui():
    if not glfw.init():
        return

    window = glfw.create_window(500, 720, "Hand Control Panel", None, None)
    glfw.make_context_current(window)
    imgui.create_context()
    renderer = GlfwRenderer(window)

    while not glfw.window_should_close(window):
        glfw.poll_events()
        renderer.process_inputs()
        imgui.new_frame()

        # 启动手势线程
        if enable_gesture and not gesture_running:
            threading.Thread(target=hands_track_thread, daemon=True).start()

        # 启动发送线程
        if enable_send and not send_running:
            threading.Thread(target=loop_send_thread, daemon=True).start()

        # 绘制面板
        menu()

        # 渲染
        gl.glClear(gl.GL_COLOR_BUFFER_BIT)
        imgui.render()
        renderer.render(imgui.get_draw_data())
        glfw.swap_buffers(window)

    renderer.shutdown()
    glfw.terminate()

# ===================== 主程序 =====================
def main():
    # 打开串口
    if not serial1.openPort("COM4"):
        print("串口打开失败！程序退出")
        return
    print("串口打开成功！")

    # 启动UI
    my_imgui()

    # 退出清理
    s.stop_thread_event.set()
    serial1.closePort()
    print("程序已安全退出")

if __name__ == "__main__":
    main()