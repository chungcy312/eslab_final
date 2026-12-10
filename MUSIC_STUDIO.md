# STM32 Music Studio

## 不連 STM32 預覽

```sh
cd /Users/ccy/STM32CubeIDE/workspace_2.2.0/ESLAB_FINAL
python3 python/studio.py --demo
```

選擇 Tuner、Metronome 或 Both；節拍器可調整 40–240 BPM 並按 Start / Stop。示範模式的音高是固定模擬資料，節拍以畫面閃爍呈現，不會錄音或播放蜂鳴聲。

## 連接 STM32

1. 在 STM32CubeIDE 開啟 ESLAB_FINAL，重新 Build 並燒錄。使用 B-L475E-IOT01A1 的 ST-LINK USB 埠。
2. 外接低電位觸發的主動式蜂鳴器：訊號接 Arduino D7（PA4），GND 共地，VCC 使用與模組及開發板相容的電源。板上 LED2（PB14）也會隨節拍切換。
3. 安裝 `python3 -m pip install pyserial`，執行 `python3 python/studio.py`。若不能自動辨識，使用 `python3 python/studio.py --port /dev/cu.usbmodem...`。
4. 開啟後選 Metronome 或 Both、設定 BPM、按 Start；回到 Tuner 會停止節拍器。Both 同時顯示並執行調音與節拍器，語音控制仍可用。Metronome 與 Both 互切時保留運轉狀態。

目前是軟體整合，尚需實板驗證。開始後第一拍在一個拍長後發生；改速度會重新計時。重新開機回到 Tuner、60 BPM、停止狀態。關閉 UI 不會自動停止板上的節拍器。

## UART 協定

USART1 / ST-LINK VCP，115200 baud、8N1；每條 ASCII 指令以換行結尾：

- `MODE TUNER`：切換調音並停止節拍器。
- `MODE METRONOME`：切換節拍器。
- `MODE BOTH`：同時執行調音和節拍器；從 Tuner 進入時節拍器仍需按 Start。
- `BPM 120`：設定速度，範圍 40–240。
- `START`、`STOP`：啟動、停止；START 在 Metronome 或 Both 模式有效。
- `STATUS`：查詢狀態。

每個命令回傳一行 JSON，例如 `{"type":"state","mode":"metronome","bpm":120,"running":true,"error":""}`；節拍時回傳 `{"type":"beat"}`。調音資料維持原本的 JSON 格式。蜂鳴器脈衝約 80 ms，拍號、重音與節奏型態未提供。

TIM6、USART1 中斷與 D7 初始化在 `Core/Src/main.c` 的 USER CODE 區塊；若用 CubeMX 更改時鐘，需同步檢查 TIM6 的 80 MHz 時鐘假設。DFSDM 在節拍器模式仍持續收音，但停止調音分析和資料輸出。

## 語音控制

選擇 Metronome 或 Both 模式後，板載麥克風會辨識英文 **up** 和 **down**，每次使 BPM 加 10 或減 10，範圍 40–240。節拍器停止時也可調整。辨識事件會回傳 UART 狀態，UI 會顯示新的 BPM；改變速度會重新開始下一拍的計時。Tuner 模式不啟用語音辨識。Demo 模式沒有錄音或語音辨識。

沿用 [語音辨識專案](https://github.com/estherhan1/ESlab_final_speechcontrol) 的模型、特徵與判斷門檻。建議在安靜環境、距麥克風 10–30 cm 說話，每次間隔約 2 秒；蜂鳴器可能干擾辨識。切換模式後需先累積約一秒音訊。原模型只針對一位說話者微調，實際準確度需驗證。

麥克風 DMA 由 tuner 與語音辨識共用，不另外啟動第二個 DMA。推論在主迴圈中執行；TIM6 及 SysTick 中斷持續控制節拍和蜂鳴器。AI 函式庫位於 `Middlewares/ST/AI/`，使用附帶的 ST 授權條款。若 CubeIDE 已開啟，先 Refresh 專案，必要時關閉並重新開啟專案以載入 `.cproject` 的 include 和 linker 設定，再 Clean 和 Build。尚未實板驗證推論速度、音訊不遺失及語音辨識率。

## 蜂鳴器聲音開關

節拍器有 `Sound: ON/OFF` 控制，也可以使用 UART 或 BLE 指令 `SOUND ON`、`SOUND OFF`。關閉時會立即停止 D7 蜂鳴器輸出，LED 和節拍仍運行；重新開機預設 ON。這只是開關，並非連續音量調整。原設計是低電位觸發主動式蜂鳴器，能否調整音量取決於實際蜂鳴器與驅動電路，尚需確認型號及接線。聲音／速度都可透過 BLE 和 UART 狀態同步。

Both 模式共用麥克風，蜂鳴器聲音可能干擾調音和語音辨識；連續處理音訊及 BLE 的實際效能和時序仍需在板上驗證。
