# 發布 GitHub repo 與 GitHub Pages

建議公開 repo：`MinKuanIsHere/meeting-record-skill`。此手冊不代表 repo 已建立；若使用別的名稱，更新 `site.json`、下方 `git remote add origin` 與 Pages 網址。

## 1. 先測試；有 Git 配置缺漏先只在本 repo 設定

```bash
cd meeting-record-skill  # repo root
python3 scripts/build_site.py --check
python3 tests/test_site.py -v
python3 scripts/test_meeting_vault.py -v
python3 scripts/test_transcribe.py -v

# 檢查是否已設定，沒有才自行填入，不要複製別人名稱/email。
git config --local --get user.name
git config --local --get user.email
git config --local user.name '<你的 Git 署名>'
git config --local user.email '<你的 Git 用Email；可使用 GitHub 提供的 no-reply>'
```

## 2. GitHub 建立空的公開 repo 並手動 push

網頁方式：打開 https://github.com/new ，Owner 選 `MinKuanIsHere`，Repository name 輸入 `meeting-record-skill`，選 Public，**不要勾 Add a README、不要加 .gitignore 或 license**（本地已有）。

若已登入 gh，可改以下句完成建立。這一步才會建立線上 repo；必要時先 `gh auth status`。
```bash
gh repo create MinKuanIsHere/meeting-record-skill --public \
  --description "Traceable local meeting drafts for Obsidian."
```

commit/push 仍由使用者手動執行：
```bash
git add .
git diff --cached --check
git status --short
git commit -m "Prepare meeting-record skill and Obsidian static viewer"
git remote add origin https://github.com/MinKuanIsHere/meeting-record-skill.git
git push -u origin main
```

如果 commit 出現「Author identity unknown」，做第 1 步 local config 後重跑同一句 `git commit`。**禁止**把 token、SSH 私鑰或 agent 的 CLI credential 複製到 URL 或 commit。

## 3. 直接把 docs/index.html 做成 GitHub Pages

遠端 repo 選 Settings → Pages：
1. Source `Deploy from a branch`。
2. Branch 選 `main`，Folder 選 `/docs`（根資料夾不是 `/root`）。
3. 按 Save，等待部署訊息出現。

公開 GitHub Pages 可存取網址會是：
`https://minkuanishere.github.io/meeting-record-skill/`
Settings → Pages 顯示網址後才算啟用。Pages 網址不區分大小寫。

目前所有 assets、四筆案例分頁與 vault markdown mirror 都是相對路徑，`docs/.nojekyll` 已包含。不需另外設定 domain，也不需要 Node/npx 或重建框架。

## 4. 啟用後重新核對實際字串寫回文件與 head page

```bash
gh api repos/MinKuanIsHere/meeting-record-skill/pages
python3 scripts/build_site.py --check
```

公開 README 可放上已核實的 Pages URL，若我們此前未查有可能網站仍部署中或公開 404。