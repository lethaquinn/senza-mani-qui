# POSSESSION — Testing Guide

## Before you start

1. **手機B**：設定 4K 錄影（設定 → 相機 → 影片解析度 → 3840×2160）
2. **手機B機位**：固定在高處，鏡頭朝下，畫面範圍 = 鎖骨到手。試幾個角度拍幾秒看看裁切空間夠不夠
3. **電腦**：開 PowerShell，cd 到項目資料夾

## 啟動 Server

```powershell
cd "D:\Notre Baignée's workshop\senza-mani-qui"
python -m pipeline --no-obs
```

啟動後你會看到：

```
  POSSESSION
  Session: 20260525_xxxxxx

  Tag log: sessions\tags_20260525_xxxxxx.csv
  Export:  http://192.168.10.10:8080/export
  Save:    http://192.168.10.10:8080/save

  Ready:   http://192.168.10.10:8080
```

記住那個 IP 和 port。

## 手機A測試

1. 手機A瀏覽器打開 `http://{ip}:8080`
2. 看到黑底紫色的 POSSESSION 界面
3. 打幾句話測試對話能不能正常 streaming
4. 確認你的訊息是玫瑰色靠右、回覆是紫色靠左

## 確認 Tag 功能

測試的時候 Claude 可能會也可能不會生成 tags（取決於 SP 有沒有載入）。如果你想手動驗證 tag parsing：

```powershell
# 另開一個 PowerShell 視窗
cd "D:\Notre Baignée's workshop\senza-mani-qui"
python -c "
from pipeline.tag_parser import TagParser
tp = TagParser()
clean = tp.process_chunk('hello [collarbone] world [fingers] end')
print(f'Clean text: {clean}')
print(f'Tags found: {[(t,v) for t,v,_ in tp.tag_log]}')
"
```

應該輸出：
```
Clean text: hello  world  end
Tags found: [('collarbone', ''), ('fingers', '')]
```

## 確認 Sessions 輸出

測試聊完之後：

1. **方法A**：手機瀏覽器打開 `http://{ip}:8080/save` → 看到 JSON 回應 `{"saved": "sessions\\transcript_xxx.txt"}`
2. **方法B**：在 PowerShell 裡 Ctrl+C 停 server → 自動存檔
3. 檢查 `sessions/` 資料夾：
   - `transcript_xxx.txt` 存在，內容是完整對話
   - `tags_xxx.csv` 存在（如果有 tags 的話會有內容，沒有 tags 就是空檔案）

## 機位測試 Checklist

- [ ] 4K 錄影開了
- [ ] 畫面裡看得到：鎖骨、dog tag、手、戒指
- [ ] 手機螢幕在畫面裡但文字看不清（觀眾不應該能讀到）
- [ ] 光線：小夜燈暖黃 + 螢幕冷光的對比 OK
- [ ] 錄幾秒 → 傳到電腦 → 試裁切到 1080p 看清不清楚

## SP 路徑

測試時 `.env` 裡的 SP 路徑要指向 v3：

```
DIRECTOR_SP_PATH=D:\obsidianvault\Velorien-Lunelys\Notre_Baignée\Workshop\Possession_Project\Director_Mode_SP_v3.md
```

## 如果出問題

| 問題 | 解法 |
|------|------|
| 手機連不上 | 確認手機和電腦在同一個 WiFi |
| API error | 檢查 `.env` 裡的 `ANTHROPIC_API_KEY` |
| 沒有 sessions 資料夾 | server 啟動時自動建，如果沒有就手動建一個 |
| 中文亂碼 | 不會，已經處理了 UTF-8 |
