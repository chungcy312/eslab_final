# STM32 Music Studio 期末報告

- `report.tex`：LaTeX 原始碼。
- `figures/yin.png`：由本專案建立的合成訊號示意圖，並非實機測量。
- PDF：`../output/pdf/STM32_Music_Studio_Report.pdf`。

在 macOS 安裝 TeX Live（含 XeLaTeX、ctex、TikZ）後，從專案根目錄執行：

```sh
cd latex
xelatex -interaction=nonstopmode -halt-on-error report.tex
xelatex -interaction=nonstopmode -halt-on-error report.tex
```

原始碼使用 macOS 的 STHeiti 字型；在其他系統編譯時，請將開頭的 `\setCJKmainfont` 與 `\setCJKsansfont` 改為已安裝的繁體中文字型。報告封面中的 demo 影片網址須在實際上傳後補上，實板展示項目也請依現場結果核對。
