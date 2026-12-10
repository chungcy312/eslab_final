# Music Studio BLE for macOS

雙擊 `build/Music Studio BLE.app` 啟動；首次使用請允許藍牙權限。也可在終端機執行：

```sh
open "$(pwd)/MusicStudioMac/build/Music Studio BLE.app"
```

使用示範：按「無板示範」，再選 Tuner、Metronome 或 Both。模擬模式不會錄音、辨識語音或發聲。

連接開發板：在 STM32CubeIDE 對 ESLAB_FINAL Refresh、Clean、Build，燒錄含 BLE 的韌體，讓板子供電並開啟 Mac 藍牙。App 會搜尋 `MusicStudio`，或按「重新掃描」。連線後模式、BPM 與 Start/Stop 透過 BLE 傳送；板上語音 UP / DOWN 的 BPM 更新會透過 BLE 回到 App。調音器資料來自 STM32 麥克風。BLE 與原 UART UI 使用同一個板上狀態，無需開啟電腦 UART UI。STM32 節拍器仍須外接主動式低電位蜂鳴器；App 暫不播放節拍聲。

App 和 STM32 間 BLE 連線目前尚未經過實機驗證。若掃描不到，檢查藍牙權限、韌體是否重新燒錄、是否有其他手機已連線，以及裝置廣播名稱。若提示不能開啟自編譯程式，可在 Finder 對 App 右鍵 → 開啟，依 macOS 提示處理。

重新建置（Apple Silicon Mac、macOS 13+、需 Xcode Command Line Tools）：

```sh
./MusicStudioMac/build.sh
```

BLE 使用 20-byte state、ASCII 命令，UUID 與結構詳見 `../MusicStudioIOS/README.md`。目前 BLE 服務未設定配對認證，只適合受控環境測試。
