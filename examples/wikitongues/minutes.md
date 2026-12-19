---
meeting-record-schema: 1
title: "WIKITONGUES 公開對話實測"
date: null
category: "其他"
tags: ["asr-validation", "mandarin", "wikitongues"]
status: draft
summary: "公開對話、端午敘事與 CPU ASR 歸檔驗證。"
open_actions: 0
unresolved: ["不是正式會議；方言辨識、發言者與日期待核對", "會議日期不明"]
---
> [!warning] 草稿，待人工確認
> 本紀錄由 AI 整理；不清楚或缺乏證據的欄位不可當作已確認事實。

# WIKITONGUES 公開對話｜CPU ASR 流程驗證

> 這不是正式會議紀錄。公開多人對話樣本僅用以驗證語音轉錄、摘要與 Obsidian 歸檔，不會虛構會議決議或待辦。

## 會議資訊

- 會議名稱：WIKITONGUES Changjiu 與 Chaofen 對話（90 秒擷取）
- 日期：未提供，無法由語音確認
- 時間：未提供，無法由現有資料確認
- 地點／連結：未提供，無法由現有資料確認
- 主持人／記錄人：不適用；來源為公開對話。AI 整理草稿。
- 出席者／發言者：WIKITONGUES 頁面列名 Changjiu、Chaofen；各段落發言者身分未驗證。
- 缺席者：不適用於公開對話樣本。

## 摘要

逐字稿呈現地方語言／方言背景，以及與端午節、粽子、爬山和童年受傷有關的生活敘事。ASR 對非常規國語詞彙、人名和地名辨識不穩定，以下內容只作為待核對的草稿，不把辨識結果當成正式引述。

## 議程與討論主題

1. 語言、地域與自身背景的提及（00:00–00:27）。
2. 端午節活動與食物敘事（約 00:29–00:57）。
3. 童年爬山、跌倒與照料的回憶（約 01:01–01:29）。

依據：`cpu-small-transcript.json` 的時間戳與文字。

## 決議事項

未辨識出決議；這段資料不是決策會議，不從生活談話推斷決定。

## Action items

未辨識出明確 action items，不虛構負責人或截止日期。

## 下次會議

未提供，無法由現有資料確認。

## 待釐清事項

- 這不是正式會議，會議時間、議程與主持人資訊無法確認。
- 原始資料為貴陽話／西南官話對話，small 模型的逐字稿有部分人名、地名及方言詞不一定正確，需回聽原文核對。
- 轉錄工具未執行講者分離，不聲稱已知各段的發言者身分。
- 這次只實測 90 秒；一小時會議的 CPU 速度、記憶體及品質仍須以實際繁中錄音測試。

## 語音授權來源

- WIKITONGUES: Changjiu and Chaofen speaking Guiyangese (Southwestern Mandarin)
- 作者與原始資料頁：https://commons.wikimedia.org/wiki/File:WIKITONGUES-_Changjiu_and_Chaofen_speaking_Guiyangese_(Southwestern_Mandarin).oga
- 授權：Creative Commons Attribution-ShareAlike（音訊頁面所載授權）；90 秒轉碼測試版本亦附來源。
- 原始音檔：https://upload.wikimedia.org/wikipedia/commons/3/37/WIKITONGUES-_Changjiu_and_Chaofen_speaking_Guiyangese_%28Southwestern_Mandarin%29.oga

## 來源與原始資料

- 逐字稿：[[undated-wikitongues-asr-test-transcript|逐字稿]]
- 會議錄音：原始公開語料 `https://upload.wikimedia.org/wikipedia/commons/3/37/WIKITONGUES-_Changjiu_and_Chaofen_speaking_Guiyangese_%28Southwestern_Mandarin%29.oga`（衍生取樣未隨 repo 提供）。
- 附件：先前流程驗證的人工測試附件只記錄路徑，未讀取內容，亦不納入公開成果。

