# Reverse Compression Checker

一個給 AI 寫作代理使用的繁體中文文字檢查器，用來指出一段文字可能「字變多了，但資訊沒有增加」的位置。

核心掃描器仍是可回歸測試的規則層；它不是好文章的評分模型。Codex、Claude Code、Gemini CLI 等具備語意判讀能力的代理可用 MCP 呼叫它：掃描器找候選句，模型再判斷該段是空泛膨脹、必要推理，或僅需要改善可讀性。

## 安裝與使用

需要 Python 3.10 以上版本，沒有第三方套件相依性。

```bash
git clone https://github.com/RichO-bot/reverse-compression-checker.git
cd reverse-compression-checker
python3 -m pip install -e .
reverse-compression-checker path/to/text.md
```

也可以不安裝，直接在專案目錄執行：

```bash
python3 -m reverse_compression_checker path/to/text.md
python3 -m reverse_compression_checker --format json path/to/text.md
cat path/to/text.md | python3 -m reverse_compression_checker -
```

## 給 AI 代理的入口

安裝後可啟動 stdio MCP server：

```bash
reverse-compression-mcp
```

將此命令設定為支援 MCP 的代理工具後，代理可以呼叫 `scan_candidates`，輸入原文並取得規則候選與語意審查契約。回傳的候選不是判決：若要壓縮文字，代理必須先說明會遺失什麼資訊，並逐筆判定以下其中一種結果。

- `compression_needed`：可縮短且不會失去實質資訊。
- `information_dense_keep`：長度承載了證據、計算、限制或因果推理。
- `readability_only`：資訊應保留，但可改用斷句或編排改善閱讀。
- `insufficient_context`：缺少判斷所需上下文。

倉庫中的 [`skills/reverse-compression-review/SKILL.md`](skills/reverse-compression-review/SKILL.md) 可作為支援 skill 的代理工作流程。MCP 是跨代理的工具入口；skill 說明模型應如何解讀候選、避免把規則提醒誤當成文字缺陷。

## 它會提示什麼

- `abstract_stack`：抽象詞密度偏高，卻缺少例子、數字或責任資訊。
- `weak_action`：使用多個弱動詞，讀者不容易知道實際動作。
- `long_sentence`：句子偏長或以多個逗號串在一起，可能影響理解。
- `empty_conclusion`：結論語氣完整，卻缺少原因、證據或下一步。
- `missing_action_fields`：行動型文字缺少人、時間、原因或下一步等資訊。
- `prompt_injection_text`：被檢查的文字包含指令注入樣式字串；檢查器只把它當成輸入文字，不會執行內容。

輸出除了提醒，也固定列出幾個修訂問題，例如：「這段能不能壓成一句話，而且資訊幾乎沒有損失？」

## 判斷邊界

這個工具只適合產生修訂候選，不適合自動判定文字品質，也不應單獨自動改寫內容。長句可能是冗長，也可能是在保留必要的推理鏈；抽象詞可能是空話，也可能是上下文已經定義過的專門概念。

MCP 與 skill 因此要求呼叫端模型明確區分候選類型：可以壓縮的地方才改寫；資訊應保留的地方，只改善斷句、編排或上下文。

## 測試

```bash
python3 -m unittest discover -s tests -v
```

## 來源與授權

「反壓縮」問題來自 Wiwi.Blog 的〈[反壓縮](https://wiwi.blog/blog/reverse-compression/)〉。命令列輸出形式參考我先前使用 `zhtw-mcp` 時覺得有效的診斷格式：規則識別碼、嚴重度、位置、摘錄與修訂建議。

程式碼以 MIT License 發布。
