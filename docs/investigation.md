# 調べた順番と、分かったこと

2026年12月27日の記録です。PC名やMACアドレスなど、個人や機器を特定できる値は省いています。

考え方と結論は [README](../README.md) にまとめています。

## 1. スリープの方式を確かめる

```powershell
powercfg /a
```

このPCで使えるのは、次の3つでした。S3は非対応です。

- スタンバイ (S0 低電力アイドル)
- 休止状態
- 高速スタートアップ

S0方式では、スリープに入るとデスクトップアプリが自動で止まります（[Microsoft][apps]）。常駐型のリモート操作アプリも、スリープ中は使えない可能性があります（推測）。

## 2. スリープ中の給電を確かめる

[01_power_check.py](../code/usb-hid/01_power_check.py) を入れて、約1時間スリープさせました。

LEDは、電源が入ってから5分間だけ速く点滅し、そのあとはゆっくり点滅します。途中で給電が切れれば、速い点滅に戻るか、消えるはずです。

**結果：** 1時間後も、ゆっくり点滅していました。給電は続いています。

## 3. USBのキー入力で起こす

| 回 | 送ったもの | 結果 |
|---|---|---|
| 1 | F15キー | 送信前に、手で起こした可能性が高い（判定できず） |
| 2 | F15キー | 復帰の記録なし |
| 3 | 左Ctrlキー | 復帰の記録なし。USBの接続は、復帰信号のあとに動き出した |
| 4 | スペースキー、マウス移動、中ボタン | 復帰の記録なし |

### 引っかかった点：スリープ中に送った最初のキーは捨てられる

CircuitPythonでは、USBの休止中に `send_report()` を呼ぶと、キーではなく復帰信号が送られます。そのため、USBが動き出したあとに、キーを送り直す必要があります。

[02_wake_test.py](../code/usb-hid/02_wake_test.py) の `wake_usb()` が、その処理です。

### 途中の機器を調べる

```powershell
Get-PnpDevice -PresentOnly -Class Keyboard | ForEach-Object {
  "=== $($_.InstanceId)"
  $id = $_.InstanceId
  while ($id -and $id -notmatch '^(ACPI|HTREE|ROOT)\\') {
    "$((Get-PnpDevice -InstanceId $id).FriendlyName) | $id"
    $id = (Get-PnpDeviceProperty -InstanceId $id -KeyName DEVPKEY_Device_Parent).Data
  }
}
```

Pico Wは、USBハブを通ってPCにつながっていました。

Microsoftの資料では、外付けのUSBキーボードとマウスは、画面をつけられる機器とされています。ただし、節電のために無効になる場合があるとも書かれています（[Microsoft][wake]）。

**原因は特定できていません。** 候補は、USBハブ、Windowsの節電、Pico Wの見え方の3つです。

## 4. Wi-Fiで起こす

```powershell
Get-NetAdapterAdvancedProperty | Where-Object RegistryKeyword -match 'Wake|WoW' | Format-Table Name, DisplayName, DisplayValue
```

「Wake on Magic Packet」は有効でした。

Pico WをWi-Fiにつなぎ、3分後から2分間、Magic Packetを送り続ける設定で試しました。

**結果：** 復帰の記録はありませんでした。

Microsoftの資料では、Wi-Fiは「SoCを起こせるが、画面はつけられない」機器に分類されています（[Microsoft][wake]）。

## 5. 方針を変える

必要なのは、外からPCを使えることです。そこで、電源接続中のスリープを止めました。

なお、Microsoftの資料には、電源（AC）をつなぐと画面が5秒間つくとも書かれています（[Microsoft][wake]）。スマートプラグで充電器を入れ直す方法は、まだ試していません。

## 参考にした公開情報

- [Modern standby wake sources（Microsoft）][wake]
- [Integrating apps with modern standby（Microsoft）][apps]
- [jadaroo/pico-wakeup](https://github.com/jadaroo/pico-wakeup)：Pico WでLinuxのThinkPadを起こす例
- [jetkvm/kvm #120](https://github.com/jetkvm/kvm/issues/120)：USB入力を真似る機器でPCが起きない報告
- [pikvm/pikvm #1419](https://github.com/pikvm/pikvm/issues/1419)：DellのWindows 11ノートでの報告

[wake]: https://learn.microsoft.com/en-us/windows-hardware/design/device-experiences/modern-standby-wake-sources
[apps]: https://learn.microsoft.com/en-us/windows-hardware/design/device-experiences/integrating-apps-with-modern-standby
