# 严格对应你的C++代码 | 纯同步模式 | 适配Arduino RP2040 | 多线程循环发送
import serial
import threading
import time
import ctypes
import time

kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)

class LARGE_INTEGER(ctypes.Structure):
    _fields_ = [("QuadPart", ctypes.c_longlong)]

QueryPerformanceFrequency = kernel32.QueryPerformanceFrequency
QueryPerformanceCounter = kernel32.QueryPerformanceCounter

def high_precision_sleep(duration):
    freq = LARGE_INTEGER()
    if QueryPerformanceFrequency(ctypes.byref(freq)) == 0:
        raise OSError(f"Error getting performance frequency: {ctypes.get_last_error()}")

    target_count = LARGE_INTEGER()
    current_count = LARGE_INTEGER()

    if QueryPerformanceCounter(ctypes.byref(current_count)) == 0:
        raise OSError(f"Error getting performance counter: {ctypes.get_last_error()}")

    target_count.QuadPart = current_count.QuadPart + int(duration * freq.QuadPart)

    while True:
        if QueryPerformanceCounter(ctypes.byref(current_count)) == 0:
            raise OSError(f"Error getting performance counter: {ctypes.get_last_error()}")
        if current_count.QuadPart >= target_count.QuadPart:
            break



class SerialPort:
    def __init__(self):
        self.ser = None
        self.isOpened = False  #

    def __del__(self):
        self.closePort()

    def clearBuffer(self):
        if self.isOpened:
            self.ser.reset_input_buffer()  # 对应 PURGE_RXCLEAR
            self.ser.reset_output_buffer()  # 对应 PURGE_TXCLEAR

    # 打开串口（适配Arduino RP2040）→ 完全对应C++ openPort
    def openPort(self, portName):
        if self.isOpened:
            return True

        try:

            self.ser = serial.Serial(
                port=portName,
                baudrate=115200,
                exclusive=True,
                timeout=0.001,
                write_timeout=0.001
            )

            self.clearBuffer()  # 开机清空缓冲区
            self.isOpened = True
           # print(f"✅ {portName} 打开成功 (115200 8N1)")
            return True

        except Exception as e:
            print(str(e))
            #print(f"打开 {portName} 失败！检查串口是否被占用")
            return False

    # 同步读取串口回执 → 完全对应C++ readData
    def readData(self):
        if not self.isOpened:
            return ""
        buf = bytearray(1024)
        # 同步阻塞读取
        bytesRead = self.ser.readinto(buf)
        self.clearBuffer()
        return buf[:bytesRead].decode('utf-8', errors='ignore')

    # 同步发送数据 → 完全对应C++ sendData（保留你注释回执的逻辑）
    def sendData(self, data):
        if not self.isOpened:
            print("❌ 串口未打开")
            return False
        high_precision_sleep(0.005)#高精度延迟
        try:
            # 同步发送数据
            data_bytes = data.encode('utf-8')
            bytesSent = self.ser.write(data_bytes)

            # 校验发送长度
            if bytesSent != len(data_bytes):
                raise Exception("发送长度不匹配")

            return True

        except:
            #print("发送失败->重新打开串口")
            # 发送失败 → 关闭并重连COM4 → 严格对应C++逻辑
            self.closePort()
            self.openPort("COM4")
            return False

    # 关闭串口 → 完全对应C++ closePort
    def closePort(self):
        if self.isOpened:
            self.ser.close()
            self.ser = None
            self.isOpened = False
            #print("\n🔌 关闭")


# ======================== 多线程循环发送函数 ========================
# 线程停止标志（安全退出，和C++线程逻辑一致）
stop_thread_event = threading.Event()





# ======================== 主函数（使用方式） ========================
