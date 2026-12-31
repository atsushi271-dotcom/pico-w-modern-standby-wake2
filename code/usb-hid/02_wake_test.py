# USB HID（キーボードとマウス）で、スリープ中のPCを起こせるか試す
# 使い方：この中身を CIRCUITPY ドライブの code.py に上書き保存し、すぐPCをスリープにする
#
# 電源が入って3分後から、10秒ずつ順に送る（間は20秒）
#   1回目に長くつく … スペースキー
#   2回目に長くつく … マウスを左右に動かす
#   3回目に長くつく … マウスの中ボタン
# 注意：スリープにせず待つと、作業中の画面にスペースが入力される
import time
import board
import digitalio
import supervisor
import usb_hid

WAIT_MINUTES = 3

led = digitalio.DigitalInOut(board.LED)
led.direction = digitalio.Direction.OUTPUT

keyboard = mouse = None
for device in usb_hid.devices:
    if device.usage_page == 0x01 and device.usage == 0x06:
        keyboard = device
    if device.usage_page == 0x01 and device.usage == 0x02:
        mouse = device


def send(device, report):
    try:
        device.send_report(report)
    except OSError as e:
        print("send failed:", e)


def wake_usb():
    if not supervisor.runtime.usb_connected:
        send(keyboard, bytes(8))
        limit = time.monotonic() + 3
        while time.monotonic() < limit:
            if supervisor.runtime.usb_connected:
                break
            time.sleep(0.01)


def burst(device, press, release):
    end = time.monotonic() + 10
    while time.monotonic() < end:
        wake_usb()
        send(device, press)
        time.sleep(0.05)
        send(device, release)
        time.sleep(0.3)


end = time.monotonic() + WAIT_MINUTES * 60
while time.monotonic() < end:
    led.value = True
    time.sleep(0.1)
    led.value = False
    time.sleep(1.9)

TESTS = (
    (keyboard, bytes((0, 0, 0x2C, 0, 0, 0, 0, 0)), bytes(8)),  # スペースキー
    (mouse, bytes((0, 20, 0, 0)), bytes((0, 236, 0, 0))),      # マウスを左右に動かす
    (mouse, bytes((4, 0, 0, 0)), bytes(4)),                    # マウスの中ボタン
)
for device, press, release in TESTS:
    led.value = True
    burst(device, press, release)
    led.value = False
    time.sleep(20)

while True:
    time.sleep(1)
