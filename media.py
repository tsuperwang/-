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


BLE_DEVICE_NAME = "My_Hand"
UART_SERVICE_UUID = "6E400001-B5A3-F393-E0A9-E50E24DCCA9E"
UART_RX_CHAR_UUID = "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"
UART_TX_CHAR_UUID = "6E400003-B5A3-F393-E0A9-E50E24DCCA9E"
CONNECT_TIMEOUT = 10.0


global fingerdict ;
fingerdict = {"0":[[2, 0, 135, 45],  [3, 0, 135, 45],  [5, 20, 90, 20]],
              "1": [[7, 30, 130, 45],  [4, 0, 135, 35],   [6, 20, 110, 20]],
              "2":[[8, 0, 100, 53],[9, 0, 100, 58], [12, 10, 80, 10]],
              "3":[[10, 0, 135, 50], [11, 20, 135, 65], [13, 20, 110, 20]] ,
              "4":[[15, 10, 80, 0],   [1, 40, 130, 80], [14, 30, 135, 30], [0, 0, 135, 45]]
}
fingerdict2 = {"0":[[2, 0, 135, 45],  [3, 0, 135, 45],  [5, 20, 90, 20]],
              "1": [[7, 30, 130, 45],  [4, 0, 135, 35],   [6, 20, 110, 20]],
              "2":[[8, 0, 100, 53],[9, 0, 100, 58], [12, 10, 80, 10]],
              "3":[[10, 0, 135, 50], [11, 20, 135, 65], [13, 20, 110, 20]] ,
              "4":[[15, 10, 80, 0],   [1, 40, 130, 80], [14, 30, 135, 30], [0, 0, 135, 45]]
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
        print(f"[BLE TX] {command}")
        await self.client.write_gatt_char(self.rx_char, payload, response=False)


async def interactive_terminal(device: BLEDevice) -> None:
    """
    连接 BLE 后进入交互终端。
    """
    client = MyHandBleClient(device)
    await client.connect()

    print()
    print("BLE bridge terminal started.")
    print("Input is forwarded to the lower controller line by line.")
    print("Examples:")
    print("  servo:0:90")
    print("  finger:0:90:90:60")
    print("  fingerpose:0:20:0:40")
    print("  thumbpose:40:20:20:10")
    print("  home")
    print("Type 'exit' or 'quit' to leave.")
    print()

    loop = asyncio.get_running_loop()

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
        fstr = "finger:4:90:90:70:120"
        await client.send_line(fstr)
        await asyncio.sleep(0.1)
        await asyncio.sleep(1)
        #fstr = f"finger:4:{fingerdict[str(4)][0][3]}:{fingerdict[str(4)][1][3]}:{fingerdict[str(4)][2][3]}"
        input()
        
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
