# Reverse Compression Checker

一個規則式的繁體中文文字檢查器，用來指出一段文字可能「字變多了，但資訊沒有增加」的位置。

它不是文字生成器，也不是好文章的評分模型。它只提供可以被人工判斷的提醒，例如抽象詞是否堆疊、行動說明是否缺少必要資訊、句子是否長到影響理解。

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

## 它會提示什麼

- `abstract_stack`：抽象詞密度偏高，卻缺少例子、數字或責任資訊。
- `weak_action`：使用多個弱動詞，讀者不容易知道實際動作。
- `long_sentence`：句子偏長或以多個逗號串在一起，可能影響理解。
- `empty_conclusion`：結論語氣完整，卻缺少原因、證據或下一步。
- `missing_action_fields`：行動型文字缺少人、時間、原因或下一步等資訊。
- `prompt_injection_text`：被檢查的文字包含指令注入樣式字串；檢查器只把它當成輸入文字，不會執行內容。

輸出除了提醒，也固定列出幾個修訂問題，例如：「這段能不能壓成一句話，而且資訊幾乎沒有損失？」

## 判斷邊界

這個工具只適合產生修訂候選，不適合自動判定文字品質，也不應單獨自動改寫內容。長句可能是冗長，也可能是在保留必要的推理鏈。

## 測試

```bash
python3 -m unittest discover -s tests -v
```

## 來源與授權

「反壓縮」問題來自 Wiwi.Blog 的〈[反壓縮](https://wiwi.blog/blog/reverse-compression/)〉。命令列輸出形式參考我先前使用 `zhtw-mcp` 時覺得有效的診斷格式：規則識別碼、嚴重度、位置、摘錄與修訂建議。

程式碼以 MIT License 發布。
