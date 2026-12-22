# 板子錄音

在 repo 根目錄執行。第一次先安裝環境：

```sh
python3 -m venv .venv
.venv/bin/python -m pip install numpy scipy pyserial
```

接上 STM32 板子，燒錄錄音韌體（需安裝 STM32CubeIDE）：

```sh
programmer=$(find /Applications/STM32CubeIDE.app/Contents/Eclipse/plugins -name STM32_Programmer_CLI -type f -print -quit)
"$programmer" -c port=SWD mode=UR -w model/KWS_UpDown_record.elf -v -rst
```

錄音。看到「說！」再說畫面上的句子：

```sh
.venv/bin/python training/record_simple.py --speaker speaker2 --session board1
```

把 `data/recordings/speaker2_board1.zip` 上傳給收件者。再錄一次請換 `--session`。

用 Mac 電腦麥克風時，先 `brew install ffmpeg`，錄音指令加 `--source computer`。

> 本資料夾是錄音工具快照。以上指令請先在終端機切換到 `ESLAB_FINAL/tools/speech_recording`。燒錄錄音 ELF 會覆寫目前 STM32 韌體；錄完後請在 STM32CubeIDE 重新 Build／燒錄 ESLAB_FINAL，以恢復 tuner、節拍器與 BLE。錄音 ZIP 留在本機 `data/recordings/`，請自行檢查後再傳給組員。
