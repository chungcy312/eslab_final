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

使用語音專案 `abc1d5d` 的中文 TC-ResNet8 模型，取代原本英文 up/down 模型。板載麥克風在 Tuner、Metronome、Both 模式辨識：「調音模式」、「節拍模式」、「一起使用」、「快十拍」、「慢十拍」、「開始」、「停止」、「閉嘴」和「開聲音」。新版將「靜音」訓練為非指令，不應用來觸發關閉聲音。開始僅在節拍器或 Both 模式有效；訓練模式獨占麥克風，因此不支援語音指令。BPM 在 40–240 範圍內，狀態透過 UART／BLE 更新 UI。Demo 沒有語音辨識。

新版模型以 3 位說話者的資料訓練，其他人或不同環境的辨識率可能較低。模型使用 1.5 秒音訊、300 Hz 高通及 log-mel；判定等待與冷卻會造成數秒間隔。語音專案的獨立韌體報告約 115 ms／次推論；整合後主迴圈、BLE、調音與中斷效能尚未經實板量測，可能影響即時性或造成音訊積壓，需實板驗證。模型訓練資料包含非商用授權來源，詳見[上游模型 README](https://github.com/estherhan1/ESlab_final_speechcontrol/tree/abc1d5d/model/chinese_tcres8_hp300_3speakers_bizui)。

麥克風 DMA 由 tuner 與語音辨識共用，不另外啟動第二個 DMA。推論在主迴圈中執行；TIM6 及 SysTick 中斷持續控制節拍和蜂鳴器。AI 函式庫位於 `Middlewares/ST/AI/`，使用附帶的 ST 授權條款。若 CubeIDE 已開啟，先 Refresh 專案，必要時關閉並重新開啟專案以載入 `.cproject` 的 include 和 linker 設定，再 Clean 和 Build。尚未實板驗證推論速度、音訊不遺失及語音辨識率。

## 蜂鳴器聲音開關

節拍器有 `Sound: ON/OFF` 控制，也可以使用 UART 或 BLE 指令 `SOUND ON`、`SOUND OFF`。關閉時會立即停止 D7 蜂鳴器輸出，LED 和節拍仍運行；重新開機預設 ON。這只是開關，並非連續音量調整。原設計是低電位觸發主動式蜂鳴器，能否調整音量取決於實際蜂鳴器與驅動電路，尚需確認型號及接線。聲音／速度都可透過 BLE 和 UART 狀態同步。

Both 模式共用麥克風，蜂鳴器聲音可能干擾調音和語音辨識；連續處理音訊及 BLE 的實際效能和時序仍需在板上驗證。

## 節奏訓練與錄音更新（2026-12-22）

節拍器的 `feature/rhythm-training`（`bf6cfe5`）加入四種節奏拍手練習，已移植到目前專案。選擇 Training、調好 BPM，再點選節奏即可開始；前四拍是預備拍，之後依選定節奏拍手。STOP 結束並保留最後成績。切換模式會停止訓練。為維持拍手判定，Training 獨占麥克風處理，不同時執行 tuner 與語音辨識；離開後恢復原本功能。

- Offbeat：每拍中間拍手；Triplet：每拍的 1/3、2/3 拍手。
- Horse 1–4：每拍第 1、4 個十六分音符拍手；Horse 1–2：每拍第 1、2 個十六分音符拍手。
- 以拍長 T = 60000/BPM 毫秒與最短目標間隔 D 判定：PERFECT 為偏差 ≤ min(4% T, 20% D)，GREAT ≤ min(8% T, 35% D)，GOOD ≤ min(12% T, 45% D)。D：Offbeat = T、Triplet = T/3、Horse = T/4。超出 GOOD 的拍手為 EXTRA；目標未被命中則為 MISS。漏拍及多拍各得 0 分、連擊歸零。
- 每個命中目標分別得 100／90／80 分；MISS 和 EXTRA 各得 0 分。總分 = 所有已結算目標與 EXTRA 的分數總和 ÷ 數量，從本次開始累計；停止報告的分類數量與誤差統計則為最近最多 16 個結果。多拍會增加一次 0 分，而且未命中的目標還會計入一次 MISS。
- 使用 MIC／「麥克風測試」查看聲音峰值和拍手估計 BPM，設定 THRESH／門檻為背景與拍手峰值之間的數值（預設 800；範圍 10–30000）。蜂鳴器可能被麥克風誤判；先在沒有拍手時測試，必要時增加距離。
- 訓練開始會重置計數；運作中先 STOP 才能改 BPM。訓練時蜂鳴器脈衝為 20 ms，LED／Sound 開關繼續有效。為避免將蜂鳴器或回音當作拍手，請先靜音／開聲比較 MIC 峰值；麥克風無法可靠區分同時發生且相似的拍手與回音。

UART 指令：`MODE TRAINING`、`TRAIN`、`TRAIN 3`、`TRAIN 14`、`TRAIN 12`、`MIC`、`THRESH 800`、`STOP`（亦接受 `PAUSE`）。訓練狀態每 200 ms 輸出一行 `type: training` JSON，STOP 時另輸出 `training_summary` 的評分分布、平均偏差、平均絕對偏差與標準差；BLE 狀態版本升為 3，使用新版 Mac／iPhone App。畫面顯示最新結果，BLE 更新可能略過極快節奏下的個別中間事件；板上總分仍累計整次練習。無板 Demo 只模擬預備拍，不會偵測拍手或給真實分數。

語音專案 `0352a2f` 增加中文詞句錄音流程；新版 `abc1d5d` 的中文模型已另外整合。錄音程式與專用 ELF 放在 `tools/speech_recording/`，操作見該目錄 `RECORDING.md`。**燒錄錄音 ELF 會暫時取代目前整合韌體**，錄完要重新燒錄 ESLAB_FINAL 才能使用 tuner、節拍器和 BLE；不會自動錄音或上傳。

本次為手動移植不同專案的功能，並非 Git 歷史上的 merge commit。已以交叉編譯及主機端的基本計時測試檢查，實際 BLE、音訊 DMA、訓練準確度及 tuner／語音切換仍需實板驗證。原本 256-sample DMA 半緩衝區改成 16 samples（約 1 ms），以保留上游拍手評分的時間解析度；語音仍以 256 samples 讀取。新增的較頻繁中斷可能影響效能，請優先在板上確認既有模式。

在專案根目錄可重跑無硬體的音訊與節奏測試：

```sh
clang -std=c11 -Wall -Wextra -Itests/mocks -ICore/Inc tests/rhythm_session_test.c Core/Src/rhythm_session.c Core/Src/rhythm_training.c -lm -o /tmp/rhythm_session_test && /tmp/rhythm_session_test
clang -std=c11 -Wall -Wextra -Itests/mocks_audio -ICore/Inc tests/shared_audio_test.c Core/Src/tuner.c -lm -o /tmp/shared_audio_test && /tmp/shared_audio_test
```

## 訓練畫面節拍引導

Training 顯示一條拍長進度線：移動圓點代表畫面估計的目前拍內位置，青綠標記為拍手目標，灰色標記為節拍器點。四拍預備時先聽節拍；訓練開始後依標記拍手。每條線代表一拍，結尾是下一個節拍點。

訓練畫面的「節拍引導」開關可顯示或隱藏這條進度線，預設開啟。這只影響畫面，不影響 STM32 訓練與計分；重新開啟程式後會恢復預設。

- Offbeat：`拍 — &`，在 `&` 拍手。
- Triplet：`拍 — 2 — 3`，在第 2、3 等分拍手。
- Horse 1–4：將一拍分成 `1 e & a` 四份，在 `1`、`a` 拍手。
- Horse 1–2：同樣分成四份，在 `1`、`e` 拍手。

圖示根據 UART beat 事件或 BLE beat 狀態變化錨定，再以 BPM 在本機插值；板子不傳精確的拍點時間戳或裝置／電腦時鐘同步資料。傳輸、繪圖延遲以及 BLE 的一位元事件合併可能讓圖示延遲或略過拍點，沒有事件時只到達一拍末端並停止等待，不會自行推測後續拍點。以蜂鳴器／板上 LED 作為練習基準，評分仍使用 STM32 自己的時鐘；畫面不能用於校正毫秒誤差。無板示範以本機計時器模擬。
