# Pico Wで、スリープ中のノートPCを起こせるか試した記録

外出先から自宅のノートPCを使うために、Raspberry Pi Pico Wで「遠隔で起こす装置」を作ろうとした記録です。

**結論：このPCは起こせませんでした。代わりに、電源につないでいる間はスリープさせない設定にしました。**

装置は完成していません。ここに残すのは、**何を考え、何を調べ、どう判断したか**です。

> **English summary:** I tried to wake a Modern Standby (S0) laptop, a Dell XPS 13 9315 on Windows 11, with a Raspberry Pi Pico W. I used USB HID input through a USB hub, then Wi-Fi magic packets. Neither produced a wake event in the Windows log. A direct USB connection was not tested. I ended up disabling sleep on AC power instead.

## どう考えて進めたか

| | 考えたこと | 調べて分かったこと | 判断 |
|---|---|---|---|
| **1** | 定番のWake-on-LANで起こせるはず | PCに有線LANがない | Pico WをUSBキーボードに見せる |
| **2** | USBのキー入力なら起きるはず | スリープ中もPico Wに給電は続く。しかしPCは起きない | テストの繰り返しをやめ、ログを見る |
| **3** | 原因は送り方か、PC側か | キーやマウスなど、何を送っても復帰の記録がない | USBを使わず、Wi-Fiで起こす |
| **4** | Wi-Fiなら、USBハブの影響を受けない | PCの設定は有効。それでも復帰の記録がない | 手段ではなく、目的を見直す |
| **5** | 本当に「起こす」必要があるのか | 外から使えれば、起こす必要はない | **電源接続中はスリープさせない** |

コマンドと結果の詳細は [docs/investigation.md](docs/investigation.md) にあります。

## 学んだこと

1. **目的に戻る。** 必要だったのは「起こす装置」ではなく、「外からPCを使えること」でした。
2. **テストを重ねる前に、ログを見る。** 何が起きたかは、Windowsが時刻つきで記録していました。
3. **前提を先に確かめる。** スリープにはS0とS3の2つの方式があり、起こし方も変わります。どちらかは `powercfg /a` で分かります。
4. **結果は、条件まで記録する。** 一時、「USBキーボードで起きた」と思い込んでいました。実際に押したのは、PC本体のキーボードでした。

## 試した方法と結果

| 方法 | 結果 | 確認できていないこと |
|---|---|---|
| 有線LANで起こす | 不可（有線LANがない） | なし |
| Pico WからUSBで起こす | 起きなかった | **PCに直結した場合**（今回はUSBハブ経由） |
| Pico WからWi-Fiで起こす | 起きなかった | 起動信号がPCに届いていたか |
| スリープさせない | **採用** | 画面が消えたあとも、外から使い続けられるか |

## 役に立ったコマンド：スリープの記録を見る

スリープに入った理由（506）と、抜けた理由（507）が分かります。

```powershell
Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='Microsoft-Windows-Kernel-Power'; Id=506,507; StartTime=(Get-Date).AddMinutes(-30)} |
  Sort-Object TimeCreated |
  ForEach-Object { "{0:HH:mm:ss}  {1}  {2}" -f $_.TimeCreated, $_.Id, ($_.Message -replace '\s+',' ') }
```

## 採用した設定

電源接続中だけ、スリープまでの時間を「なし」にします。

```powershell
# 1. いまの値を控える（単位は秒、16進数で表示される）
powercfg /query SCHEME_CURRENT SUB_SLEEP STANDBYIDLE

# 2. 電源接続中はスリープしない
powercfg /change standby-timeout-ac 0

# 元に戻すとき（単位は分。この例は120分）
powercfg /change standby-timeout-ac 120
```

- PCは起きたままになります。離れるときは、必ずロックしてください（Windowsキー＋L）。
- 電気代と発熱は増えます。

## 環境

| 項目 | 内容 |
|---|---|
| PC | Dell XPS 13 9315（有線LANなし、USB-Cのみ） |
| OS | Windows 11 Home 26H2（ビルド 26300） |
| スリープの方式 | S0 低電力アイドル（モダンスタンバイ）。S3は非対応 |
| Wi-Fi | Intel Wi-Fi 6E AX211 |
| マイコン | Raspberry Pi Pico W（初代、RP2040） |
| ソフト | CircuitPython 11.0.1 |
| USBの接続 | 汎用USBハブ（`05E3:0610`）経由 |

## コード

| ファイル | 内容 |
|---|---|
| [01_power_check.py](code/usb-hid/01_power_check.py) | スリープ中も給電が続くかを、LEDで確かめる |
| [02_wake_test.py](code/usb-hid/02_wake_test.py) | キーとマウスの入力を、順に送る |
| [wifi-magic-packet/code.py](code/wifi-magic-packet/code.py) | Wi-Fiで起動信号（Magic Packet）を送る |

使い方は、CircuitPythonを入れたPico Wの `code.py` に、中身を保存するだけです。

Wi-Fi版には設定ファイルも必要です。[settings.toml.example](code/wifi-magic-packet/settings.toml.example) を参考に、`settings.toml` を作ってください。**パスワードを書いた `settings.toml` は公開しないでください。**

## まだ試していない方法

- Pico Wを、USBハブを通さずPCに直結する
- 充電器を抜き挿しして起こす（スマートプラグで遠隔化できる可能性がある）
- Pico Wと小型モーターで、本体のキーを押す

## 補足

- 1台のPCでの記録です。機種や設定が違えば、結果も変わります。
- 調査、コード、文章の作成には、AIアシスタントのClaudeを使いました。方針の判断と、実機での作業と確認は自分で行いました。

## ライセンス

[MIT License](LICENSE)
