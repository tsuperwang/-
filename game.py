"""
手势识别模块（基于 MediaPipe Tasks API，适用于 mediapipe >= 0.10.0）
使用方法：
    import gesture_recognition as gr
    gr.init()
    while True:
        print(gr.getgesture())   # 返回 "石头", "剪刀", "布" 或 "未知"
"""

import cv2
import mediapipe as mp
import math
import os
import urllib.request

# 全局变量
_hand_landmarker = None
_cap = None

# 模型下载地址（轻量模型，适合实时）
MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task"
MODEL_PATH = "hand_landmarker.task"

def _download_model():
    """如果本地没有模型文件，则自动下载"""
    if not os.path.exists(MODEL_PATH):
        print("正在下载手势模型（仅首次）...")
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
        print("下载完成。")

def init(camera_index=0):
    """初始化摄像头和 HandLandmarker，仅需调用一次"""
    global _hand_landmarker, _cap

    _cap = cv2.VideoCapture(camera_index)
    if not _cap.isOpened():
        raise IOError("无法打开摄像头")

    _download_model()

    # 创建 HandLandmarker 实例
    base_options = mp.tasks.BaseOptions(model_asset_path=MODEL_PATH)
    options = mp.tasks.vision.HandLandmarkerOptions(
        base_options=base_options,
        num_hands=1,
        min_hand_detection_confidence=0.7,
        min_tracking_confidence=0.5,
        running_mode=mp.tasks.vision.RunningMode.IMAGE   # 我们手动处理视频帧
    )
    _hand_landmarker = mp.tasks.vision.HandLandmarker.create_from_options(options)

def _angle(p1, p2, p3):
    """计算 p2 为顶点时的夹角（度），输入为 mediapipe 归一化坐标点"""
    x1, y1 = p1.x, p1.y
    x2, y2 = p2.x, p2.y
    x3, y3 = p3.x, p3.y
    v1 = (x1 - x2, y1 - y2)
    v2 = (x3 - x2, y3 - y2)
    dot = v1[0]*v2[0] + v1[1]*v2[1]
    norm1 = math.hypot(*v1)
    norm2 = math.hypot(*v2)
    cos_val = max(min(dot / (norm1 * norm2 + 1e-6), 1.0), -1.0)
    return math.degrees(math.acos(cos_val))

def _is_finger_open(landmarks, mcp, pip, tip, threshold=160):
    """通过角度判断一根手指是否伸直"""
    return _angle(landmarks[mcp], landmarks[pip], landmarks[tip]) > threshold

def getgesture():
    """捕获一帧，识别手势，展示画面，返回手势字符串"""
    global _hand_landmarker, _cap
    if _hand_landmarker is None:
        raise RuntimeError("请先调用 init()")

    ret, frame = _cap.read()
    if not ret:
        return "未知"

    frame = cv2.flip(frame, 1)
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    # 转换为 MediaPipe Image
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    result = _hand_landmarker.detect(mp_image)

    gesture = "未知"

    if result.hand_landmarks:
        for hand_landmarks in result.hand_landmarks:
            # 绘制关键点与连接线
            h, w, _ = frame.shape
            for idx in range(21):
                landmark = hand_landmarks[idx]
                cx, cy = int(landmark.x * w), int(landmark.y * h)
                cv2.circle(frame, (cx, cy), 5, (0, 255, 0), -1)

            # 连接线（MediaPipe 默认连接）
            connections = [
                (0,1),(1,2),(2,3),(3,4),     # 拇指
                (0,5),(5,6),(6,7),(7,8),     # 食指
                (0,9),(9,10),(10,11),(11,12),# 中指
                (0,13),(13,14),(14,15),(15,16),# 无名指
                (0,17),(17,18),(18,19),(19,20),# 小指
                (5,9),(9,13),(13,17)          # 手掌连接
            ]
            for start, end in connections:
                cx1, cy1 = int(hand_landmarks[start].x * w), int(hand_landmarks[start].y * h)
                cx2, cy2 = int(hand_landmarks[end].x * w), int(hand_landmarks[end].y * h)
                cv2.line(frame, (cx1, cy1), (cx2, cy2), (0, 255, 0), 2)

            # 判断手指伸直
            fingers = [
                _is_finger_open(hand_landmarks, 2, 3, 4),   # 拇指
                _is_finger_open(hand_landmarks, 5, 6, 8),   # 食指
                _is_finger_open(hand_landmarks, 9, 10, 12), # 中指
                _is_finger_open(hand_landmarks, 13, 14, 16),# 无名指
                _is_finger_open(hand_landmarks, 17, 18, 20) # 小指
            ]
            open_count = sum(fingers)

            if open_count == 0:
                gesture = "石头"
            elif open_count == 2 and fingers[1] and fingers[2]:
                gesture = "剪刀"
            elif open_count == 5:
                gesture = "布"

    # 显示手势文字
    cv2.putText(frame, gesture, (50, 80),
                cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 2)
    cv2.imshow("game", frame)
    cv2.waitKey(1)

    return gesture

def release():
    """释放资源"""
    global _cap
    if _cap:
        _cap.release()
    cv2.destroyAllWindows()
