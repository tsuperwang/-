
FINGER_PARAMS = {"0":[[2, 0, 120, 0],  [3, 0, 135, 0],  [5, 0, 135, 0]],
              "1": [[7, 0, 120, 0],  [4, 0, 135, 0],   [6, 0, 135, 0]],
              "2":[[8, 0, 120, 0],[9, 0, 135, 0], [12, 0, 120, 0]],
              "3":[[30, 0, 135, 0], [11, 0, 100, 0], [13, 0, 135, 0]] ,
              "4":[[15, 20, 120, 20],   [1, 75, 130, 75], [14, 85, 135, 85]]
}

# 可调超线性参数（新增 MIN_COUPLING_GAIN）
COUPLING_EXPONENT = 2          # 超线性指数，推荐2~4
MAX_COUPLING_GAIN = 2          # 最大前倾时分差放大倍数，推荐2~4
MIN_COUPLING_GAIN = 0.5        # 【新增】最小耦合增益，保证低前倾有基础差分能力，推荐0.3~1.0

# 可调弯曲死区参数
BEND_DEADZONE = 10
DEADZONE_COMPENSATION = 0.2

# 核心开关：开启后牺牲少量前倾保证侧偏差分足够，关闭则优先保证前倾
PRIORITIZE_ROLL = True

# 前倾允许最大损失比例，默认最多降50%的前倾角度（原0.5保持不变）
MAX_PITCH_LOSS_RATIO = 0.2


def angle_to_servo(finger_id: int, bend_angle: float, roll_angle: float, pitch_angle: float) -> list:#实际：第一个参数是roll，第二个参数是bend
    params = FINGER_PARAMS[str(finger_id)]
    left_arr, right_arr, bend_arr = params
    min_l, max_l, reset_l = left_arr[1], left_arr[2], left_arr[3]
    min_r, max_r, reset_r = right_arr[1], right_arr[2], right_arr[3]
    min_b, max_b, reset_b = bend_arr[1], bend_arr[2], bend_arr[3]
    stroke_l = max_l - reset_l
    stroke_r = max_r - reset_r
    stroke_b = max_b - reset_b

    # 输入钳位
    bend_angle = max(0, min(90, bend_angle))
    roll_angle = max(-30, min(30, roll_angle))
    pitch_angle = max(0, min(90, pitch_angle))

    # 弯曲死区补偿
    if bend_angle <= BEND_DEADZONE:
        k_b = (bend_angle / BEND_DEADZONE) * DEADZONE_COMPENSATION
    else:
        k_b = DEADZONE_COMPENSATION + (1 - DEADZONE_COMPENSATION) * (bend_angle - BEND_DEADZONE) / (90 - BEND_DEADZONE)
    s_b = reset_b + k_b * stroke_b
    s_b = max(reset_b, min(max_b, s_b))

    # 【优化1】差分映射：增加最小耦合增益 + 双向动态调整k_p
    k_p_target = pitch_angle / 90.0
    k_r = roll_angle / 30.0
    min_k_p = k_p_target * (1 - MAX_PITCH_LOSS_RATIO)  # 允许的最小前倾比例

    # 【优化1】耦合因子增加最小增益，避免前倾为0时差分直接归零
    coupling_factor = MIN_COUPLING_GAIN + MAX_COUPLING_GAIN * (k_p_target ** COUPLING_EXPONENT)
    target_diff = abs(k_r) * coupling_factor * 0.5 * min(stroke_l, stroke_r)
    target_diff = target_diff * (1 if k_r >= 0 else -1)

    k_p = k_p_target
    base_l, base_r = 0.0, 0.0

    if PRIORITIZE_ROLL and abs(target_diff) > 0:
        found = False

        # 【优化2】先尝试原逻辑：降低k_p（牺牲前倾腾空间）
        for i in range(int(MAX_PITCH_LOSS_RATIO * 100) + 1):
            current_kp = k_p_target - i * 0.01
            if current_kp < min_k_p:
                break
            base_l = current_kp * stroke_l
            base_r = current_kp * stroke_r
            # 计算当前k_p下能支持的最大差分
            max_diff_possible = min(base_l, stroke_r - base_r) if target_diff >= 0 else min(stroke_l - base_l, base_r)
            if abs(target_diff) <= max_diff_possible:
                k_p = current_kp
                found = True
                break

        # 【优化3】如果降低k_p不行，尝试增加k_p（双向搜索，牺牲小部分前倾精度换差分）
        if not found:
            current_kp = k_p_target + 0.01
            while current_kp <= 1.0:
                base_l = current_kp * stroke_l
                base_r = current_kp * stroke_r
                max_diff_possible = min(base_l, stroke_r - base_r) if target_diff >= 0 else min(stroke_l - base_l, base_r)
                if abs(target_diff) <= max_diff_possible:
                    k_p = current_kp
                    found = True
                    break
                current_kp += 0.01

        # 【优化4】极端情况兜底：使用最大k_p并钳位差分
        if not found:
            k_p = 1.0

    # 最终差分计算
    base_l = k_p * stroke_l
    base_r = k_p * stroke_r
    diff_max = min(base_l, stroke_r - base_r)
    diff_min = max(-(stroke_l - base_l), -base_r)
    diff_clamped = max(diff_min, min(diff_max, target_diff))

    s_l = reset_l + base_l - diff_clamped
    s_r = reset_r + base_r + diff_clamped
    s_l = max(reset_l, min(max_l, s_l))
    s_r = max(reset_r, min(max_r, s_r))

    return [finger_id, round(s_l, 2), round(s_r, 2), round(s_b, 2)]

print(angle_to_servo(0,0,8,0))