# テスト1・2：PCのスリープ中も、Picoに給電が続くか
# 使い方：この中身を CIRCUITPY ドライブの code.py に上書き保存する
#
# LEDの見方
#   速い点滅（1秒に約5回） … 電源が入ってから5分以内
#   ゆっくり点滅（2秒に1回） … 5分以上、電気が途切れていない
#   消えたまま             … 給電が止まっている
import time
import board
import digitalio

FAST_MINUTES = 5

led = digitalio.DigitalInOut(board.LED)
led.direction = digitalio.Direction.OUTPUT
start = time.monotonic()

while True:
    fast = time.monotonic() - start < FAST_MINUTES * 60
    led.value = True
    time.sleep(0.1)
    led.value = False
    time.sleep(0.1 if fast else 1.9)
