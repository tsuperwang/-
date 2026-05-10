import random
import time

import glfw
import OpenGL.GL as gl
import imgui
from imgui.integrations.glfw import GlfwRenderer
import myserial as s
import  trans
import cv2
import gestrue
from gestrue import gesture_dict

# ===================== 普通浮点数变量（全版本兼容） =====================
nailbend = 0.0
nailroll = 0.0
nailpitch = 0.0
middlebend = 0.0
middleroll = 0.0
middlepitch = 0.0
ringbend = 0.0
ringroll = 0.0
ringpitch = 0.0
littlebend = 0.0
littleroll = 0.0
littlepitch = 0.0
thumbbend = 0.0
thumbroll = 0.0
thumbpitch = 0.0
serial1 = s.SerialPort()
enable_gesture = False   # 启用手势
enable_send = False      # 启用串口发送
enable_game = False
enable_input = False
init = False
gestruerunning = False
sendrunning = False
gamerunning = False
# 你的手指数组
fingers_array = [
            [nailroll,nailbend , nailpitch],
            [middleroll,middlebend, middlepitch],
            [ringroll,ringbend , ringpitch],
            [littleroll,littlebend, littlepitch],
            [thumbbend, thumbroll, thumbpitch]
        ]
fingers_array2 = [
            [nailroll,nailbend , nailpitch],
            [middleroll,middlebend, middlepitch],
            [ringroll,ringbend , ringpitch],
            [littleroll,littlebend, littlepitch],
            [thumbbend, thumbroll, thumbpitch]
        ]


now_list = [
            [nailroll,nailbend , nailpitch],
            [middleroll,middlebend, middlepitch],
            [ringroll,ringbend , ringpitch],
            [littleroll,littlebend, littlepitch],
            [thumbbend, thumbroll, thumbpitch]
        ]
def add_lists(list1, list2):
    """对两个列表的对应元素进行加法运算"""
    return [a + b for a, b in zip(list1, list2)]

def subtract_lists(list1, list2):
    """对两个列表的对应元素进行减法运算"""
    return [a - b for a, b in zip(list1, list2)]
def smooth_move(finger_list:list):
    global now_list
    diff_list = [subtract_lists(finger_list[0],now_list[0]),subtract_lists(finger_list[1],now_list[1]),subtract_lists(finger_list[2],now_list[2]),subtract_lists(finger_list[3],now_list[3]),subtract_lists(finger_list[4],now_list[4])]
    #diff_list = [[i/3 for i in diff_list[0]],[i/3 for i in diff_list[1]],[i/3 for i in diff_list[2]],[i/3 for i in diff_list[3]],[i/3 for i in diff_list[4]]]
    middle_list = [add_lists(now_list[0],diff_list[0]),add_lists(now_list[1],diff_list[1]),add_lists(now_list[2],diff_list[2]),add_lists(now_list[3],diff_list[3]),add_lists(now_list[4],diff_list[4])]

    for i in range(0, 5):
        # if fingers_array2[i] == fingers_array[i]:
        #     continue
        # else:
        #     fingers_array2[i] = fingers_array[i]
        if i == 4:
            templst = trans.angle_to_servo(i, middle_list[i][1], middle_list[i][0], middle_list[i][2])
            send_content = f'finger:4:{templst[1]}:{templst[2]}:{templst[3]}:90\n'
            serial1.sendData(send_content)
            # print(f"[{count}] 已发送: {send_content.strip()}")
        else:
            templst = trans.angle_to_servo(i, middle_list[i][0], middle_list[i][1], middle_list[i][2])
            send_content = f'finger:{templst[0]}:{templst[1]}:{templst[2]}:{templst[3]}\n'
            serial1.sendData(send_content)
            # print(f"[{count}] 已发送: {send_content.strip()}")
        now_list = middle_list



def loop_send_thread():
    """
    多线程循环发送函数
    :param serial_port: 你的串口对象
    :param send_msg: 要循环发送的消息
    :param interval: 发送间隔（秒）
    """
    global serial1,sendrunning,init,nailbend,nailroll,nailpitch,middlebend,middleroll,middlepitch,ringbend,ringroll,ringpitch,littlebend,littleroll,littlepitch,thumbbend,thumbroll,thumbpitch,enable_input
    if sendrunning:
        return
    sendrunning = True
    count = 0
    # 循环发送（未收到停止信号则持续执行）
    while not s.stop_thread_event.is_set():
        if not enable_send:
            sendrunning = False
            return
        if enable_input:
            instr = input("请输入控制命令")
            for i in gesture_dict.keys():
                if i in instr:
                    nailbend = gesture_dict[i][0][1]
                    nailroll = gesture_dict[i][0][0]
                    nailpitch = gesture_dict[i][0][2]
                    middlebend = gesture_dict[i][1][1]
                    middleroll = gesture_dict[i][1][0]
                    middlepitch = gesture_dict[i][1][2]
                    ringbend = gesture_dict[i][2][1]
                    ringroll = gesture_dict[i][2][0]
                    ringpitch = gesture_dict[i][2][2]
                    littlebend = gesture_dict[i][3][1]
                    littleroll = gesture_dict[i][3][0]
                    littlepitch = gesture_dict[i][3][2]
                    thumbbend = gesture_dict[i][4][0]
                    thumbroll = gesture_dict[i][4][1]
                    thumbpitch = gesture_dict[i][4][2]
        fingers_array = [
            [nailroll,nailbend , nailpitch],
            [middleroll,middlebend, middlepitch],
            [ringroll,ringbend , ringpitch],
            [littleroll,littlebend, littlepitch],
            [thumbbend, thumbroll, thumbpitch]
        ]

        if init:
            print(fingers_array)
            init = False
            nailbend = 0.0
            nailroll = 0.0
            nailpitch = 0.0
            middlebend = 0.0
            middleroll = 0.0
            middlepitch = 0.0
            ringbend = 0.0
            ringroll = 0.0
            ringpitch = 0.0
            littlebend = 0.0
            littleroll = 0.0
            littlepitch = 0.0
            thumbbend = 0.0
            thumbroll = 0.0
            thumbpitch = 0.0
        smooth_move(fingers_array)
        # 发送间隔（可修改）
        #time.sleep(interval)
    print("🛑 发送线程已安全停止")
# ===================== 菜单函数（修复所有API错误） =====================
def menu():
    global nailbend, nailroll, nailpitch
    global middlebend, middleroll, middlepitch
    global ringbend, ringroll, ringpitch
    global littlebend, littleroll, littlepitch
    global thumbbend, thumbroll, thumbpitch
    global enable_gesture, enable_send,init,enable_game,enable_input
    imgui.begin("params")

    # 修复：文本在前，颜色在后s
    imgui.text_colored("Boda", 1.0, 0.0, 1.0, 1.0)
    imgui.separator()
    _, enable_gesture = imgui.checkbox("gestrue_track", enable_gesture)
    _, enable_input = imgui.checkbox("LLMin", enable_input)
    _, enable_game = imgui.checkbox("Game", enable_game)
    _, enable_send = imgui.checkbox("Serial", enable_send)
    _, init = imgui.checkbox("init", init)
    # ✅ 终极正确写法：滑动条返回值 → 直接赋值给变量（无任何类型错误）
    # 指甲
    nailroll1,nailroll = imgui.slider_float("nailroll", nailroll, 0.0, 90.0)
    _,nailbend= imgui.slider_float("nailbend", nailbend, -30.0, 30.0)
    _,nailpitch = imgui.slider_float("nailpitch", nailpitch, 0.0, 90.0)
    # 中指
    _,middleroll = imgui.slider_float("middleroll", middleroll, 0.0, 90.0)
    _,middlebend = imgui.slider_float("middlebend", middlebend, -30.0, 30.0)
    _,middlepitch = imgui.slider_float("middlepitch", middlepitch, 0.0, 90.0)
    # 无名指
    _,ringroll = imgui.slider_float("ringroll", ringroll, 0.0, 90.0)
    _,ringbend = imgui.slider_float("ringbend", ringbend, -30.0, 30.0)
    _,ringpitch = imgui.slider_float("ringpitch", ringpitch, 0.0, 90.0)
    # 小指
    _,littleroll = imgui.slider_float("littleroll", littleroll, 0.0, 90.0)
    _,littlebend = imgui.slider_float("littlebend", littlebend, -30.0, 30.0)
    _,littlepitch = imgui.slider_float("littlepitch", littlepitch, 0.0, 90.0)
    # 拇指
    _,thumbroll = imgui.slider_float("thumbroll", thumbroll, 0.0, 90.0)
    _,thumbbend = imgui.slider_float("thumbbend", thumbbend, -30.0, 30.0)
    _,thumbpitch = imgui.slider_float("thumbpitch", thumbpitch, 0.0, 90.0)
    #print(nailroll1)
    # 实时显示值
    imgui.text(f"nailroll: {nailroll:.1f}")
    imgui.end()


def hands_track():
    global nailbend, nailroll, nailpitch
    global middlebend, middleroll, middlepitch
    global ringbend, ringroll, ringpitch
    global littlebend, littleroll, littlepitch
    global thumbbend, thumbroll, thumbpitch
    global gestruerunning,enable_game
    import camera as c
    if gestruerunning or enable_game:
        return
    gestruerunning = True

    c.init()
    lastp = []
    try:
        while True:
            if(not enable_gesture):
                gestruerunning = False
                return
            # 获取参数和绘制图像
            params, frame = c.get_hand_params(draw=True)
            if params:
                for j in range(0, 5):
                    p = params[j]
                    if  j==0:
                        nailroll = p[1]
                        nailbend = p[2]
                        nailpitch = p[3]
                    elif(j==1):
                        middleroll = p[1]
                        middlebend = p[2]
                        middlepitch = p[3]
                    elif(j==2):
                        ringroll = p[1]
                        ringbend = p[2]
                        ringpitch = p[3]
                    elif(j==3):
                        littleroll = p[1]
                        littlebend = p[2]
                        littlepitch = p[3]
                    elif(j==4):
                        thumbbend = p[2]
                        thumbroll = p[1]
                        thumbpitch = p[3]
                    #p = trans.angle_to_servo(p[0], p[1], p[2], p[3])

            if frame is not None:
                cv2.imshow("手势识别", frame)

            if cv2.waitKey(1) & 0xFF == 27:  # ESC退出
                break
    finally:
        c.release()


def game_judge(my_gesture,ene_gesture):
    if my_gesture == ene_gesture:
        print("平局啦！")
    elif my_gesture == "石":
        if ene_gesture == "剪刀":
            print("我赢啦！")
        else:
            print("你赢啦！")
    elif my_gesture == "剪":
        if ene_gesture == "布":
            print("我赢啦！")
        else:
            print("你赢啦！")
    elif my_gesture == "布":
        if ene_gesture == "石头":
            print("我赢啦！")
        else:
            print("你赢啦！")
def shitou_jiandao_bu():
    global nailbend, nailroll, nailpitch
    global middlebend, middleroll, middlepitch
    global ringbend, ringroll, ringpitch
    global littlebend, littleroll, littlepitch
    global thumbbend, thumbroll, thumbpitch
    global gamerunning,enable_game,enable_gesture
    if gamerunning:
        return
    gamerunning = True
    import game as g
    g.init()
    time1 = time.time()
    diff = 0
    while True:
        gesture = g.getgesture()
        if(not enable_game):
            gameruning = False
            return

        if time.time() - time1 < 1 :
            if diff == 0:
                print(3)
            diff = time.time() - time1
            continue
        elif time.time() - time1 < 2 :
            if diff <=1:
                print(2)
            diff = time.time() - time1
            continue
        elif time.time() - time1 < 3:
            if diff <=2:
                print(1)
            diff = time.time() - time1
            continue
        #time.sleep(1)
        diff = 0
        time1 = time.time()

        print(gesture)
        if gesture == "未知":
            print("请出拳！")
            continue
        my_gesture = random.choice(["石","剪","布"])
        nailbend = gesture_dict[my_gesture][0][1]
        nailroll = gesture_dict[my_gesture][0][0]
        nailpitch = gesture_dict[my_gesture][0][2]
        middlebend = gesture_dict[my_gesture][1][1]
        middleroll = gesture_dict[my_gesture][1][0]
        middlepitch = gesture_dict[my_gesture][1][2]
        ringbend = gesture_dict[my_gesture][2][1]
        ringroll = gesture_dict[my_gesture][2][0]
        ringpitch = gesture_dict[my_gesture][2][2]
        littlebend = gesture_dict[my_gesture][3][1]
        littleroll = gesture_dict[my_gesture][3][0]
        littlepitch = gesture_dict[my_gesture][3][2]
        thumbbend = gesture_dict[my_gesture][4][0]
        thumbroll = gesture_dict[my_gesture][4][1]
        thumbpitch = gesture_dict[my_gesture][4][2]
        game_judge(my_gesture,gesture)


def my_imgui():
    if not glfw.init():
        return
    window = glfw.create_window(480, 640, "Menu", None, None)
    glfw.make_context_current(window)

    imgui.create_context()
    renderer = GlfwRenderer(window)
    while not glfw.window_should_close(window):
        glfw.poll_events()
        renderer.process_inputs()
        imgui.new_frame()

        if enable_game == True and (not gamerunning):
            game = s.threading.Thread(
                target=shitou_jiandao_bu,

                daemon=True
            )
            game.start()
        if enable_gesture == True and (not gestruerunning):
            hands_trackthread = s.threading.Thread(
                target=hands_track,

                daemon=True
            )
            hands_trackthread.start()

        if enable_send == True and (not sendrunning):
            sendthread = s.threading.Thread(
                target=loop_send_thread,

                daemon=True
            )
            sendthread.start()

        menu()

        gl.glClear(gl.GL_COLOR_BUFFER_BIT)
        imgui.render()
        renderer.render(imgui.get_draw_data())
        glfw.swap_buffers(window)

    renderer.shutdown()
    glfw.terminate()
# ===================== 主程序 =====================
def main():
    if not serial1.openPort("COM4"):
        print("程序退出")
        exit()
    print("🚀 串口发送线程已启动，开始循环发送...")
    imgui_thread = s.threading.Thread(
        target=my_imgui,

        daemon=True
    )
    # 3. 启动多线程（循环发送，不阻塞主线程）
    sendthread = s.threading.Thread(
        target=loop_send_thread,

        daemon=True
    )
    hands_trackthread = s.threading.Thread(
        target=hands_track,

        daemon=True
    )

    #sendthread.start()
    #hands_trackthread.start()
    #imgui_thread.start()
    my_imgui()


if __name__ == "__main__":
    main()