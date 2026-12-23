# Music Studio：Windows BLE 使用方式

Windows 10/11 電腦需要支援 BLE 的藍牙介面，以及已安裝 Python 3（含 tkinter 和 pip）。STM32 需要燒錄本專案支援 BLE 的韌體，並透過 USB 或其他電源供電；USB 不需要連接電腦，也不需要開啟 UART UI。

1. 在 Windows 開啟藍牙。確認沒有其他 Mac／手機已連接板子：目前板子通常只能同時連一個 BLE client。
2. 將整個專案資料夾複製到 Windows，雙擊 `python/start_ble_windows.bat`。首次執行會透過 pip 安裝 `bleak`，需要網路連線。
3. 程式自動搜尋 `MusicStudio`，右上角顯示 `Connected · BLE MusicStudio` 後即可操作。開啟節拍器聲音仍需要板上接妥的蜂鳴器。

也可以在 PowerShell 執行：

```powershell
cd 路徑\ESLAB_FINAL
py -3 -m pip install bleak
py -3 python\studio.py --ble
```

如果有多塊同名裝置，可使用 `py -3 python\studio.py --ble --ble-address AA:BB:CC:DD:EE:FF` 指定 Windows 看到的地址。連不上時先確認韌體、板子供電、電腦藍牙、其他 BLE client 是否斷線；程式會持續重新搜尋。某些藍牙轉接器／Windows 設定可能需要更新驅動程式。

原有模式保持可用：`py -3 python\studio.py --demo` 無板示範；UART 先安裝 `py -3 -m pip install pyserial`，再執行 `py -3 python\studio.py --port COM3`（依實際連接埠調整）。BLE 模式不需安裝 pyserial。BLE 與 UART 共享板上狀態；語音或其他控制引起的 BPM 變化會回傳 UI。

節拍動畫根據收到的 beat 狀態估算，受 BLE 延遲影響；節奏訓練的判定由 STM32 執行。程式依目前韌體 BLE 協定實作，仍需在 Windows 與實際板子驗證。
