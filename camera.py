import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import math
from typing import List, Optional, Tuple

# 全局变量
_detector = None
_cap = None
_MODEL_PATH = "hand_landmarker.task"

# 手指配置
_FINGER_KEYPOINTS = [
    [0, 5, 6, 8],  # 食指(ID=0)
    [0, 9, 10, 12],  # 中指(ID=1)
    [0, 13, 14, 16],  # 无名指(ID=2)
    [0, 17, 18, 20],  # 小指(ID=3)
    [0, 2, 3, 4]  # 拇指(ID=4)
]


def _calculate_bend_angle(p_start, p_joint, p_end) -> float:
    """内部函数：计算关节弯曲角度"""
    v1 = [p_start.x - p_joint.x, p_start.y - p_joint.y, p_start.z - p_joint.z]
    v2 = [p_end.x - p_joint.x, p_end.y - p_joint.y, p_end.z - p_joint.z]

    dot_product = v1[0] * v2[0] + v1[1] * v2[1] + v1[2] * v2[2]
    mag1 = math.sqrt(v1[0] ** 2 + v1[1] ** 2 + v1[2] ** 2)
    mag2 = math.sqrt(v2[0] ** 2 + v2[1] ** 2 + v2[2] ** 2)

    if mag1 * mag2 == 0:
        return 0.0

    cos_angle = max(min(dot_product / (mag1 * mag2), 1.0), -1.0)
    angle_deg = math.degrees(math.acos(cos_angle))
    normalized_angle = 180 - angle_deg
    return min(max(normalized_angle, 0), 90)


def _calculate_swing_angle(j3, j2, palm_plane_normal) -> float:
    """内部函数：计算水平偏转角"""
    finger_vec = [j2.x - j3.x, j2.y - j3.y, j2.z - j3.z]

    # 投影到手掌切平面
    dot = finger_vec[0] * palm_plane_normal[0] + finger_vec[1] * palm_plane_normal[1] + finger_vec[2] * \
          palm_plane_normal[2]
    projected_vec = [
        finger_vec[0] - dot * palm_plane_normal[0],
        finger_vec[1] - dot * palm_plane_normal[1],
        finger_vec[2] - dot * palm_plane_normal[2]
    ]

    palm_x = [palm_plane_normal[2], 0, -palm_plane_normal[0]]
    palm_y = [0, 1, 0]

    x_component = projected_vec[0] * palm_x[0] + projected_vec[2] * palm_x[2]
    y_component = projected_vec[1] * palm_y[1]

    if y_component == 0:
        return 0.0

    angle = math.degrees(math.atan2(x_component, abs(y_component)))
    angle = -angle
    return max(min(angle, 30), -30)


def _get_palm_plane_normal(landmarks) -> List[float]:
    """内部函数：计算手掌平面法线"""
    p0 = landmarks[0]
    p5 = landmarks[5]
    p17 = landmarks[17]

    v1 = [p5.x - p0.x, p5.y - p0.y, p5.z - p0.z]
    v2 = [p17.x - p0.x, p17.y - p0.y, p17.z - p0.z]

    normal = [
        v1[1] * v2[2] - v1[2] * v2[1],
        v1[2] * v2[0] - v1[0] * v2[2],
        v1[0] * v2[1] - v1[1] * v2[0]
    ]

    mag = math.sqrt(normal[0] ** 2 + normal[1] ** 2 + normal[2] ** 2)
    if mag == 0:
        return [0, 0, 1]
    return [normal[0] / mag, normal[1] / mag, normal[2] / mag]


# ---------------------- 公开API ----------------------

def init(camera_id: int = 0, resolution: Tuple[int, int] = (1280, 720)) -> bool:
    """
    初始化手势识别系统，包括摄像头和模型

    Args:
        camera_id: 摄像头设备ID，默认0
        resolution: 摄像头分辨率，默认(1280,720)

    Returns:
        bool: 初始化成功返回True，失败返回False
    """
    global _detector, _cap

    try:
        # 初始化手部检测器
        base_options = python.BaseOptions(model_asset_path=_MODEL_PATH)
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            num_hands=1,
            min_hand_detection_confidence=0.7,
            min_hand_presence_confidence=0.5,
            min_tracking_confidence=0.6)
        _detector = vision.HandLandmarker.create_from_options(options)

        # 初始化摄像头
        _cap = cv2.VideoCapture(camera_id)
        _cap.set(cv2.CAP_PROP_FRAME_WIDTH, resolution[0])
        _cap.set(cv2.CAP_PROP_FRAME_HEIGHT, resolution[1])
        _cap.set(cv2.CAP_PROP_FPS, 60)
        if not _cap.isOpened():
            print("摄像头打开失败")
            return False

        return True
    except Exception as e:
        print(f"初始化失败: {e}")
        return False



def get_hand_params(draw: bool = False) -> Optional[Tuple[List[List[float]], Optional[cv2.Mat]]]:
    """
    获取当前手部控制参数

    Args:
        draw: 是否返回绘制了角度信息的图像

    Returns:
        成功返回 (params, image)，params为5个手指的参数数组，格式为[[ID, 弯曲角, 左右偏, 前倾角], ...]
        失败返回 None
        当draw=False时，image为None
    """
    global _detector, _cap

    if _detector is None or _cap is None:
        print("请先调用init()进行初始化")
        return None

    success, image = _cap.read()
    if not success:
        return None

    image = cv2.flip(image, 1)
    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_image)

    detection_result = _detector.detect(mp_image)

    if not detection_result.hand_landmarks:
        if draw:
            return [], image
        return [], None

    hand_landmarks = detection_result.hand_landmarks[0]
    palm_normal = _get_palm_plane_normal(hand_landmarks)
    control_params = []

    for finger_id in range(5):
        kps = _FINGER_KEYPOINTS[finger_id]
        palm_root = hand_landmarks[kps[0]]
        j3 = hand_landmarks[kps[1]]
        j2 = hand_landmarks[kps[2]]
        tip = hand_landmarks[kps[3]]

        joint2_angle = _calculate_bend_angle(j3, j2, tip)
        swing_angle = _calculate_swing_angle(j3, j2, palm_normal)
        joint3_angle = _calculate_bend_angle(palm_root, j3, j2)

        control_params.append([
            finger_id,
            round(joint2_angle, 1),
            round(swing_angle, 1),
            round(joint3_angle, 1)
        ])

    if draw:
        h, w, _ = image.shape
        COLORS = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255)]

        # 绘制骨骼
        HAND_CONNECTIONS = [
            (0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8),
            (5, 9), (9, 10), (10, 11), (11, 12), (9, 13), (13, 14), (14, 15), (15, 16),
            (13, 17), (17, 18), (18, 19), (19, 20), (0, 17)
        ]
        for conn in HAND_CONNECTIONS:
            p1 = (int(hand_landmarks[conn[0]].x * w), int(hand_landmarks[conn[0]].y * h))
            p2 = (int(hand_landmarks[conn[1]].x * w), int(hand_landmarks[conn[1]].y * h))
            cv2.line(image, p1, p2, (255, 255, 255), 2)

        for lm in hand_landmarks:
            x, y = int(lm.x * w), int(lm.y * h)
            cv2.circle(image, (x, y), 3, (0, 255, 0), -1)

        # 绘制角度
        for finger_id in range(5):
            kps = _FINGER_KEYPOINTS[finger_id]
            color = COLORS[finger_id]
            j3 = hand_landmarks[kps[1]]
            j2 = hand_landmarks[kps[2]]
            j3_pix = (int(j3.x * w), int(j3.y * h))
            j2_pix = (int(j2.x * w), int(j2.y * h))
            param = control_params[finger_id]

            cv2.putText(image, f"{param[1]:.0f}", (j2_pix[0] + 10, j2_pix[1] - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
            cv2.putText(image, f"{param[3]:.0f}", (j3_pix[0] + 10, j3_pix[1] - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
            cv2.putText(image, f"{param[2]:+.0f}", (j3_pix[0] - 30, j3_pix[1] - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 2)

            cv2.circle(image, j3_pix, 5, color, -1)
            cv2.circle(image, j2_pix, 5, color, -1)

        return control_params, image

    return control_params, None


def release():
    """释放资源"""
    global _detector, _cap
    if _cap is not None:
        _cap.release()
    _detector = None
    _cap = None
    cv2.destroyAllWindows()