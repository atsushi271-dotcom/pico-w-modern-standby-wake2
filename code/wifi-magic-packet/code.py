# Pico W からWi-Fiで、PCに起動信号（Magic Packet）を送る
# Wi-Fi名、パスワード、PCのアドレスは settings.toml に書く
#
# LEDの見方
#   速い点滅の連続   … settings.toml の記入もれ、または書き間違い
#   2回ずつ点滅      … その名前のWi-Fiが、Picoから見えない
#   3回ずつ点滅      … Wi-Fiは見えるが、接続を断られた
#   4回ずつ点滅      … 大文字・小文字や空白だけが違う名前のWi-Fiがある
#   ゆっくり1回ずつ  … Wi-Fiにつながり、待機中
#   長くつく         … 起動信号を送っている
import os
import time

import board
import digitalio
import socketpool
import wifi

WAIT_MINUTES = 3    # つながってから、送り始めるまでの時間
SEND_MINUTES = 2    # 送り続ける時間

led = digitalio.DigitalInOut(board.LED)
led.direction = digitalio.Direction.OUTPUT


def blink(count, on, off):
    for _ in range(count):
        led.value = True
        time.sleep(on)
        led.value = False
        time.sleep(off)


def stop_with_error(message):
    print("NG:", message)
    while True:
        blink(1, 0.1, 0.1)


def parse_mac(text):
    digits = (text or "").replace("-", "").replace(":", "").strip()
    if len(digits) != 12:
        return None
    try:
        return bytes(int(digits[i:i + 2], 16) for i in range(0, 12, 2))
    except ValueError:
        return None


SSID = os.getenv("WIFI_SSID")
PASSWORD = os.getenv("WIFI_PASSWORD")
MAC = parse_mac(os.getenv("PC_MAC"))
if not SSID or not PASSWORD:
    stop_with_error("WIFI_SSID / WIFI_PASSWORD")
if MAC is None:
    stop_with_error("PC_MAC")

PACKET = b"\xff" * 6 + MAC * 16


def why_not_connected():
    exact = similar = False
    try:
        for network in wifi.radio.start_scanning_networks():
            if network.ssid == SSID:
                exact = True
                print("found: channel", network.channel, "rssi", network.rssi, network.authmode)
            elif network.ssid.strip().lower() == SSID.strip().lower():
                similar = True
    except (RuntimeError, OSError) as e:
        print("scan NG:", e)
    finally:
        wifi.radio.stop_scanning_networks()
    if exact:
        return 3
    return 4 if similar else 2


def connect():
    while not wifi.radio.connected:
        try:
            wifi.radio.connect(SSID, PASSWORD, timeout=15)
            print("Wi-Fi OK")
        except (ConnectionError, OSError, RuntimeError) as e:
            print("Wi-Fi NG:", e)
            count = why_not_connected()
            for _ in range(8):
                blink(count, 0.2, 0.25)
                time.sleep(1.5)


def subnet_broadcast():
    ip = wifi.radio.ipv4_address.packed
    mask = wifi.radio.ipv4_subnet.packed
    return ".".join(str(a | (255 - m)) for a, m in zip(ip, mask))


def send_wake():
    pool = socketpool.SocketPool(wifi.radio)
    with pool.socket(pool.AF_INET, pool.SOCK_DGRAM) as sock:
        for address in ("255.255.255.255", subnet_broadcast()):
            for _ in range(3):
                sock.sendto(PACKET, (address, 9))
                time.sleep(0.1)


connect()
end = time.monotonic() + WAIT_MINUTES * 60
while time.monotonic() < end:
    connect()
    blink(1, 0.1, 1.9)

end = time.monotonic() + SEND_MINUTES * 60
while time.monotonic() < end:
    connect()
    led.value = True
    try:
        send_wake()
        print("sent")
    except OSError as e:
        print("send NG:", e)
    time.sleep(5)
    led.value = False
    time.sleep(5)

while True:
    connect()
    blink(1, 0.1, 1.9)
