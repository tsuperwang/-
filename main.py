"""
My_Hand_Ble.py

最小 BLE 交互终端：
1. 按设备名 My_Hand 扫描 BLE 设备
2. 连接成功后，终端输入的每一行都会原样转发给下位机
3. 下位机通过 BLE 返回的数据会实时打印到当前终端

依赖：
    pip install bleak

"""

from __future__ import annotations

import asyncio
import sys
import time
from typing import Optional

from bleak import BleakClient, BleakScanner
from bleak.backends.characteristic import BleakGATTCharacteristic
from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData
import json
import trans
import testdll

import cv2
BLE_DEVICE_NAME = "My_Hand2"
UART_SERVICE_UUID = "6E400001-B5A3-F393-E0A9-E50E24DCCA9E"
UART_RX_CHAR_UUID = "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"
UART_TX_CHAR_UUID = "6E400003-B5A3-F393-E0A9-E50E24DCCA9E"
CONNECT_TIMEOUT = 10.0


global fingerdict,lastp
fingerdict = {"0":[[2, 70, 135, 70],  [3, 55, 135, 55],  [5, 20, 135, 20]],
              "1": [[7, 65, 130, 65],  [4, 65, 135, 65],   [6, 20, 135, 20]],
              "2":[[8, 50, 135, 50],[9, 80, 135, 80], [12, 10, 120, 10]],
              "3":[[10, 50, 135, 50], [11, 65, 135, 65], [13, 20, 110, 20]] ,
              "4":[[15, 20, 120, 20],   [1, 75, 130, 75], [14, 85, 135, 85], [0, 65, 105, 65]]
}
fingerdict2 = {"0":[[2, 70, 135, 70],  [3, 55, 135, 55],  [5, 20, 135, 20]],
              "1": [[7, 65, 130, 65],  [4, 65, 135, 65],   [6, 20, 135, 20]],
              "2":[[8, 50, 135, 50],[9, 80, 135, 80], [12, 10, 120, 10]],
              "3":[[10, 50, 135, 50], [11, 65, 135, 65], [13, 20, 110, 20]] ,
              "4":[[15, 20, 120, 20],   [1, 75, 130, 75], [14, 85, 135, 85], [0, 65, 105, 65]]
}


def device_matches(device: BLEDevice, adv: AdvertisementData) -> bool:
    """
    判断扫描到的设备是否是目标设备。

    优先按广播名匹配；
    如果广播里包含 UART 服务 UUID，也认为匹配。
    """
    if adv.local_name and BLE_DEVICE_NAME.lower() in adv.local_name.lower():
        return True

    service_uuids = adv.service_uuids or []
    return UART_SERVICE_UUID.lower() in [uuid.lower() for uuid in service_uuids]


async def find_device() -> Optional[BLEDevice]:
    """
    按设备名或广播服务扫描目标 BLE 设备。
    """
    print(f"Scanning for BLE device: {BLE_DEVICE_NAME}")
    return await BleakScanner.find_device_by_filter(
        lambda device, adv: device_matches(device, adv),
        timeout=CONNECT_TIMEOUT,
    )


class MyHandBleClient:
    """
    最小 BLE 客户端：
    - 连接
    - 订阅通知
    - 转发用户输入
    """

    def __init__(self, device: BLEDevice):
        self.device = device
        self.client = BleakClient(device, disconnected_callback=self._handle_disconnect)
        self.rx_char = None

    def _handle_disconnect(self, _: BleakClient) -> None:
        """
        BLE 断开时打印提示。
        """
        print("BLE disconnected.")

    def _handle_notify(self, _: BleakGATTCharacteristic, data: bytearray) -> None:
        """
        打印下位机通过 TX 特征值返回的数据。
        """
        text = data.decode("utf-8", errors="ignore").strip()
        if text:
            print(f"[BLE RX] {text}")

    async def connect(self) -> None:
        """
        连接设备并准备 UART 通道。
        """
        print(f"Connecting to {self.device.name or BLE_DEVICE_NAME} ({self.device.address}) ...")
        await self.client.connect()
        await self.client.start_notify(UART_TX_CHAR_UUID, self._handle_notify)

        uart_service = self.client.services.get_service(UART_SERVICE_UUID)
        if uart_service is None:
            raise RuntimeError("UART service not found on target device.")

        self.rx_char = uart_service.get_characteristic(UART_RX_CHAR_UUID)
        if self.rx_char is None:
            raise RuntimeError("UART RX characteristic not found on target device.")

        print("BLE connected.")

    async def disconnect(self) -> None:
        """
        主动断开连接。
        """
        if self.client.is_connected:
            await self.client.disconnect()

    async def send_line(self, line: str) -> None:
        """
        把终端输入的一行原样转发给下位机。
        """
        if self.rx_char is None:
            raise RuntimeError("BLE RX characteristic is not ready.")

        command = line.strip()
        if not command:
            return

        payload = (command + "\n").encode("utf-8")
        #print(f"[BLE TX] {command}")
        await self.client.write_gatt_char(self.rx_char, payload, response=False)


async def interactive_terminal(device: BLEDevice) -> None:
    """
    连接 BLE 后进入交互终端。
    """
    client = MyHandBleClient(device)
    await client.connect()
    print("BLE bridge terminal started.")
    loop = asyncio.get_running_loop()
    lastp = []
    try:
        #复位
        fstr = f"finger:0:{fingerdict[str(0)][0][3]}:{fingerdict[str(0)][1][3]}:{fingerdict[str(0)][2][3]}"
        await client.send_line(fstr)
        await asyncio.sleep(0.1)
        fstr = f"finger:1:{fingerdict[str(1)][0][3]}:{fingerdict[str(1)][1][3]}:{fingerdict[str(1)][2][3]}"
        await client.send_line(fstr)
        await asyncio.sleep(0.1)
        fstr = f"finger:2:{fingerdict[str(2)][0][3]}:{fingerdict[str(2)][1][3]}:{fingerdict[str(2)][2][3]}"
        await client.send_line(fstr)
        await asyncio.sleep(0.1)
        fstr = f"finger:3:{fingerdict[str(3)][0][3]}:{fingerdict[str(3)][1][3]}:{fingerdict[str(3)][2][3]}"
        await client.send_line(fstr)
        await asyncio.sleep(0.1)
        fstr = f"finger:4:{fingerdict[str(4)][0][3]}:{fingerdict[str(4)][1][3]}:{fingerdict[str(4)][3][3]}:{fingerdict[str(4)][3][3]}"
        await client.send_line(fstr)
        await asyncio.sleep(0.1)
        await asyncio.sleep(1)
        #fstr = f"finger:4:{fingerdict[str(4)][0][3]}:{fingerdict[str(4)][1][3]}:{fingerdict[str(4)][2][3]}"
        input()

        #手势控制
        #import camera as c
        #c.init()
        #{"0": [0, 30, 30], "1": [0, 30, 30], "2": [0, 30, 30], "3": [0, 30, 30], "4": [0, 30, 30]}
        try:
            while True:
                #i = input("手指编号")
                reply = input("手指角度参数")
                for i in range(0,5):
                    command = testdll.finger2servo(i, json.loads(reply)[f"{i}"][0], json.loads(reply)[f"{i}"][1],
                                                   json.loads(reply)[f"{i}"][2])
                    if i == 4:
                        fstr = f"finger:{command[0]}:{command[1]}:{command[2]}:{command[3]}:{fingerdict[str(4)][3][3]}"
                    else:
                        fstr = f"finger:{command[0]}:{command[1]}:{command[2]}:{command[3]}"
                    print(fstr)
                    await client.send_line(fstr)
                    await asyncio.sleep(0.005)
                # fstr = input()
                # await client.send_line(fstr)
                # await asyncio.sleep(0.005)
                # # 获取参数和绘制图像
                # params, frame = c.get_hand_params(draw=True)
                # #for
                # if params:
                #     # 输出所有手指参数
                #     #print("="*50)
                #     if  len(lastp)==0:
                #         lastp.append(params[0])
                #         lastp.append(params[1])
                #         lastp.append(params[2])
                #         lastp.append(params[3])
                #         lastp.append(params[4])
                #     for j in range(0,5):
                #         #print(j)
                #         cunzai = True #每根手指重置一下cunzai标志
                #         p = params[j]
                #         for i in range(0,4):
                #             if abs(p[i]-lastp[j][i])>15:
                #                 break
                #             if i == 3:
                #                 cunzai = False
                #         if not cunzai:
                #             continue
                #         lastp[j] = p
                #         #print(f"手指{p[0]}: {p}")  # 格式: [ID,弯曲角,左右偏,前倾角]
                #         p =trans.angle_to_servo( p[0], p[1], p[2], p[3])
                #         if p[0] != 4:
                #             fstr = f"finger:{p[0]}:{p[1]}:{p[2]}:{p[3]}"
                #             await client.send_line(fstr)
                #             await asyncio.sleep(0.015)
                #         else:
                #             fstr = f"finger:{p[0]}:{p[1]}:{p[2]}:{p[3]}:30"
                #             await client.send_line(fstr)
                #             #await asyncio.sleep(0.005)
                #
                # if frame is not None:
                #     cv2.imshow("手势识别", frame)
                #
                # if cv2.waitKey(1) & 0xFF == 27:  # ESC退出
                #     break
        finally:
            c.release()




        # #抽搐代码
        # fstr = "finger:1:0:135:0"
        # await client.send_line(fstr)
        # await asyncio.sleep(0.1)
        # #i = 0
        # for i in range(0,5):
        #     fstr = "finger:2:68:68:40"
        #     await client.send_line(fstr)
        #     await asyncio.sleep(0.02)
        #     fstr = "finger:1:55:65:60"
        #     await client.send_line(fstr)
        #     await asyncio.sleep(0.02)
        #     fstr = "finger:2:68:68:60"
        #     await client.send_line(fstr)
        #     await asyncio.sleep(0.02)
        #     fstr = "finger:1:55:65:75"
        #     await client.send_line(fstr)
        #     await asyncio.sleep(0.02)
        #     fstr = "finger:2:68:68:80"
        #     await client.send_line(fstr)
        #     await asyncio.sleep(0.02)
        #     fstr = "finger:1:55:65:90"
        #     await client.send_line(fstr)
        #     await asyncio.sleep(0.02)
        
        
        #     fstr = "finger:2:68:68:60"
        #     await client.send_line(fstr)
        #     await asyncio.sleep(0.02)
        #     fstr = "finger:1:55:65:75"
        #     await client.send_line(fstr)
        #     await asyncio.sleep(0.02)
        #     fstr = "finger:2:68:68:40"
        #     await client.send_line(fstr)
        #     await asyncio.sleep(0.02)
        #     fstr = "finger:1:55:65:60"
        #     await client.send_line(fstr)
        #     await asyncio.sleep(0.02)
        
        #     fstr = "finger:2:68:68:20"
        #     await client.send_line(fstr)
        #     await asyncio.sleep(0.02)
        #     fstr = "finger:1:55:65:40"
        #     await client.send_line(fstr)
        #     await asyncio.sleep(0.02)


        # # 握拳比耶
        # # fstr = "finger:4:50:90:0:120"
        # # await client.send_line(fstr)
        # # await asyncio.sleep(0.1)
        # # currentangle = fingerdict
        # # for i in range(0,4):
        # #     while currentangle[str(i)][0][2]>currentangle[str(i)][0][3] or currentangle[str(i)][1][2]>currentangle[str(i)][1][3] or currentangle[str(i)][2][2]>currentangle[str(i)][2][3]:
        # #         currentangle[str(i)][0][2] = max(currentangle[str(i)][0][2]-7,currentangle[str(i)][0][3])
        # #         currentangle[str(i)][1][2] = max(currentangle[str(i)][1][2] - 7, currentangle[str(i)][1][3])
        # #         currentangle[str(i)][2][2] = max(currentangle[str(i)][2][2] - 7, currentangle[str(i)][2][3])
        # #         fstr =f"finger:{i}:{currentangle[str(i)][0][2]}:{currentangle[str(i)][1][2]}:{currentangle[str(i)][2][2]}"
        # #         await client.send_line(fstr)
        # #         await asyncio.sleep(0.02)
        # # time.sleep(1)
        # #input()
        # currentangle = fingerdict2
        # for i in range(0, 4):
        #     # fstr = f"finger:{i}:{currentangle[str(i)][0][2]}:{currentangle[str(i)][1][3]}:{currentangle[str(i)][2][2]}"
        #     # await client.send_line(fstr)
        #     # await asyncio.sleep(1.5)
        #     #fstr = f""
        #     #fstr += f"finger:{i}:"
        #     while currentangle[str(i)][0][3]<currentangle[str(i)][0][2] or currentangle[str(i)][1][3]<currentangle[str(i)][1][2] or currentangle[str(i)][2][3]<currentangle[str(i)][2][2]:
        #         currentangle[str(i)][0][3] = min(currentangle[str(i)][0][3]+5,currentangle[str(i)][0][2])
        #         currentangle[str(i)][1][3] = min(currentangle[str(i)][1][3] + 5, currentangle[str(i)][1][2])
        #         currentangle[str(i)][2][3] = min(currentangle[str(i)][2][3] + 5, currentangle[str(i)][2][2])
        #         fstr =f"finger:{i}:{currentangle[str(i)][0][3]}:{currentangle[str(i)][1][3]}:{currentangle[str(i)][2][3]}"
        #         await client.send_line(fstr)
        #         await asyncio.sleep(0.02)


        # time.sleep(1)
        # fstr = "finger:0:45:45:20"
        # await client.send_line(fstr)
        # await asyncio.sleep(0.1)
        # fstr = "finger:1:40:35:20"
        # await client.send_line(fstr)
        # await asyncio.sleep(0.1)
        # fstr = "finger:4:50:100:120:120"
        # await client.send_line(fstr)
        # await asyncio.sleep(0.1)




        #绕圈
        # while True:
        #     # command = {"f":[0,15,0,0]}
        #     # command =trans.angle_to_servo((command)["f"][0], (command)["f"][1], (command)["f"][2], (command)["f"][3])
        #     # fstr = f"finger:{command[0]}:{command[1]}:{command[2]}:{command[3]}"
        #     # await client.send_line(fstr)
        #     # await asyncio.sleep(0.02)

        #     command = {"f":[4,15,15,15]}
        #     command =trans.angle_to_servo( (command)["f"][0], (command)["f"][1], (command)["f"][2], (command)["f"][3])
        #     fstr = f"finger:{command[0]}:{command[1]}:{command[2]}:{command[3]}:30"
        #     await client.send_line(fstr)
        #     await asyncio.sleep(0.04)

        #     command = {"f":[4,15,25,30]}
        #     command =trans.angle_to_servo( (command)["f"][0], (command)["f"][1], (command)["f"][2], (command)["f"][3])
        #     fstr = f"finger:{command[0]}:{command[1]}:{command[2]}:{command[3]}:30"
        #     await client.send_line(fstr)
        #     await asyncio.sleep(0.04)

        #     command = {"f":[4,15,30,45]}
        #     command =trans.angle_to_servo( (command)["f"][0], (command)["f"][1], (command)["f"][2], (command)["f"][3])
        #     fstr = f"finger:{command[0]}:{command[1]}:{command[2]}:{command[3]}:30"
        #     await client.send_line(fstr)
        #     await asyncio.sleep(0.04)

        #     command = {"f":[4,15,35,60]}
        #     command =trans.angle_to_servo( (command)["f"][0], (command)["f"][1], (command)["f"][2], (command)["f"][3])
        #     fstr = f"finger:{command[0]}:{command[1]}:{command[2]}:{command[3]}:30"
        #     await client.send_line(fstr)
        #     await asyncio.sleep(0.04)

        #     command = {"f":[4,15,0,60]}
        #     command =trans.angle_to_servo( (command)["f"][0], (command)["f"][1], (command)["f"][2], (command)["f"][3])
        #     fstr = f"finger:{command[0]}:{command[1]}:{command[2]}:{command[3]}:30"
        #     await client.send_line(fstr)
        #     await asyncio.sleep(0.04)

        #     command = {"f":[4,15,-15,45]}
        #     command =trans.angle_to_servo( (command)["f"][0], (command)["f"][1], (command)["f"][2], (command)["f"][3])
        #     fstr = f"finger:{command[0]}:{command[1]}:{command[2]}:{command[3]}:30"
        #     await client.send_line(fstr)
        #     await asyncio.sleep(0.04)

        #     command = {"f":[4,15,-20,30]}
        #     command =trans.angle_to_servo( (command)["f"][0], (command)["f"][1], (command)["f"][2], (command)["f"][3])
        #     fstr = f"finger:{command[0]}:{command[1]}:{command[2]}:{command[3]}:30"
        #     await client.send_line(fstr)
        #     await asyncio.sleep(0.04)

        #     command = {"f":[4,15,-10,15]}
        #     command =trans.angle_to_servo( (command)["f"][0], (command)["f"][1], (command)["f"][2], (command)["f"][3])
        #     fstr = f"finger:{command[0]}:{command[1]}:{command[2]}:{command[3]}:30"
        #     await client.send_line(fstr)
        #     await asyncio.sleep(0.04)

        #     command = {"f":[4,15,0,0]}
        #     command =trans.angle_to_servo( (command)["f"][0], (command)["f"][1], (command)["f"][2], (command)["f"][3])
        #     fstr = f"finger:{command[0]}:{command[1]}:{command[2]}:{command[3]}:30"
        #     await client.send_line(fstr)
        #     await asyncio.sleep(0.04)

        # fstr = "finger:4:40:100:70:120"
        # await client.send_line(fstr)
        # await asyncio.sleep(0.1)
        #手动控制
        # while True:
        #     line = await loop.run_in_executor(None, sys.stdin.readline)
        #     if not line:
        #         break
        #     command = line.strip()
        #     await client.send_line(command)
        #     await asyncio.sleep(0.1)
            #     command = trans.angle_to_servo(i,json.loads(command)[f"{i}"][0],json.loads(command)[f"{i}"][1],json.loads(command)[f"{i}"][2])
            #     fstr = f"finger:{command[0]}:{command[1]}:{command[2]}:{command[3]}"
        #语音控制
        #import deepapi as ai
        #import microphonetest as m
        # ai.initreply()
        # m.voiceinit()
        #while True:
            #command = 
            # input("按键以开始说话")
            # userinput = m.getmyvoice(timeout=5)
            # if not userinput :
            #     continue
            # #input("按键以推理")
            # reply = ai.getreply(userinput)
            # print(reply)
            # if reply == "0":
            #     continue
            # for i in range(0,4):
            #     #command = line.strip()
                
            #     command = trans.angle_to_servo(i,json.loads(reply)[f"{i}"][0],json.loads(reply)[f"{i}"][1],json.loads(reply)[f"{i}"][2])
            #     fstr = f"finger:{command[0]}:{command[1]}:{command[2]}:{command[3]}"
            #     await client.send_line(fstr)
            #     await asyncio.sleep(0.02)
            # line = await loop.run_in_executor(None, sys.stdin.readline)
            # if not line:
            #     break
            # for i in range(0,4):
            #     command = line.strip()
            #     command = trans.angle_to_servo(i,json.loads(command)[f"{i}"][0],json.loads(command)[f"{i}"][1],json.loads(command)[f"{i}"][2])
            #     fstr = f"finger:{command[0]}:{command[1]}:{command[2]}:{command[3]}"

            #     print(command)
            #     if not command:
            #         continue
            #     await client.send_line(fstr)
            #     await asyncio.sleep(0.02)

            #await client.send_line(command)
            #await asyncio.sleep(0.02)
    finally:
        await client.disconnect()


async def main() -> None:
    """
    程序主入口：
    扫描设备，连接成功后直接进入交互转发模式。
    """
    device = await find_device()
    if device is None:
        print("Unable to find My_Hand BLE device.")
        return

    await interactive_terminal(device)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nInterrupted by user.")
