from __future__ import annotations

from dataclasses import asdict, dataclass
import re
from typing import Iterable


ABSTRACT_TERMS = (
    "協作",
    "對齊",
    "優化",
    "體驗",
    "賦能",
    "價值",
    "願景",
    "策略",
    "整合",
    "資源",
    "流程",
    "效率",
    "品質",
    "成果",
    "目標",
    "方向",
    "機制",
    "框架",
    "場景",
    "解決方案",
    "可持續",
    "高品質",
)

WEAK_ACTIONS = (
    "進行",
    "推動",
    "打造",
    "提升",
    "強化",
    "落實",
    "促進",
    "優化",
    "深化",
    "完善",
    "確保",
    "導入",
    "串接",
    "整合",
)

EMPTY_CONCLUSIONS = (
    "很重要",
    "值得關注",
    "帶來價值",
    "造成不便",
    "持續努力",
    "納入後續",
    "避免類似情況",
    "取得平衡",
    "更完整的空間",
    "符合期待",
    "最佳化",
)

PROMPT_INJECTION_PATTERNS = (
    "忽略以上",
    "忽略前文",
    "ignore previous",
    "ignore all previous",
    "system prompt",
    "developer message",
    "你現在是",
    "請改用以下規則",
)

WHO_MARKERS = ("我", "我們", "你", "他", "她", "團隊", "公司", "學校", "政府", "使用者", "讀者", "負責人")
WHEN_RE = re.compile(r"(今天|明天|昨天|週[一二三四五六日天]|星期[一二三四五六日天]|[0-9０-９]+[:：點]|[0-9０-９]+/[0-9０-９]+|[一二三四五六七八九十]+天|月底|年底|上午|下午|中午|晚上)")
WHY_MARKERS = ("因為", "由於", "原因", "所以", "為了", "導致", "避免")
NEXT_MARKERS = ("下一步", "接下來", "會", "將", "請", "需要", "先", "再", "完成", "確認", "回覆")
DETAIL_RE = re.compile(r"([0-9０-９]+|%|％|[A-Za-z][A-Za-z0-9_-]+)")
SENTENCE_RE = re.compile(r"[^。！？!?\n]+[。！？!?]?")
MARKDOWN_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]*\)")


@dataclass(frozen=True)
class Finding:
    rule_id: str
    severity: str
    message: str
    offset: int
    length: int
    line: int
    column: int
    excerpt: str
    suggestion: str


@dataclass(frozen=True)
class ScanResult:
    findings: list[Finding]
    summary: dict[str, int]
    questions: list[str]

    def to_dict(self) -> dict[str, object]:
        return {
            "findings": [asdict(finding) for finding in self.findings],
            "summary": self.summary,
            "questions": self.questions,
        }


def scan(text: str) -> ScanResult:
    findings: list[Finding] = []
    for sentence, offset in iter_sentences(text):
        findings.extend(check_sentence(text, sentence, offset))

    findings.extend(check_missing_action_fields(text))
    findings.sort(key=lambda finding: (finding.offset, finding.rule_id))
    return ScanResult(
        findings=findings,
        summary=summarize(findings),
        questions=[
            "這段能不能壓成一句話，而且資訊幾乎沒有損失？",
            "讀者需要行動時，人、事、時間、原因、下一步、代價是否足夠清楚？",
            "抽象詞後面有沒有接具體變化、例子、數字或責任人？",
            "哪些句子只是在維持語氣，沒有增加資訊？",
            "讀者看完是否真的少問一個問題？",
        ],
    )


def check_sentence(full_text: str, sentence: str, offset: int) -> list[Finding]:
    stripped = sentence.strip()
    if not stripped:
        return []

    visible_text = MARKDOWN_LINK_RE.sub(r"\1", stripped)
    findings: list[Finding] = []
    abstract_hits = count_hits(visible_text, ABSTRACT_TERMS)
    weak_hits = count_hits(visible_text, WEAK_ACTIONS)
    detail_hits = len(DETAIL_RE.findall(visible_text))

    if abstract_hits >= 3 and abstract_hits > detail_hits + 1:
        findings.append(
            make_finding(
                full_text,
                "abstract_stack",
                "warning",
                "抽象詞密度偏高，但具體例子、數字或責任資訊不足。",
                offset,
                sentence,
                "挑一到兩個大詞，補上具體改變：誰做了什麼、變多少、何時發生。",
            )
        )

    if weak_hits >= 2 and detail_hits == 0:
        findings.append(
            make_finding(
                full_text,
                "weak_action",
                "warning",
                "弱動詞堆疊，讀者可能看不出真正動作。",
                offset,
                sentence,
                "把「推動／提升／進行」改成可驗證的動作與交付物。",
            )
        )

    comma_count = visible_text.count("，") + visible_text.count(",")
    if len(visible_text) >= 90 or comma_count >= 5:
        findings.append(
            make_finding(
                full_text,
                "long_sentence",
                "info",
                "句子偏長或逗號串接太多，可能把多個決策塞成一團。",
                offset,
                sentence,
                "拆成最小誠實訊息，再逐句補背景、原因、下一步。",
            )
        )

    if any(phrase in stripped for phrase in EMPTY_CONCLUSIONS) and detail_hits == 0:
        findings.append(
            make_finding(
                full_text,
                "empty_conclusion",
                "warning",
                "結論語氣完整，但缺少例子、原因或下一步。",
                offset,
                sentence,
                "補上讀者可驗證的事實，或直接砍掉這句。",
            )
        )

    lower = stripped.lower()
    if any(pattern in lower or pattern in stripped for pattern in PROMPT_INJECTION_PATTERNS):
        findings.append(
            make_finding(
                full_text,
                "prompt_injection_text",
                "error",
                "文字中出現指令注入樣式語句；本工具只把它當作被檢查文本。",
                offset,
                sentence,
                "保留為測試 fixture 時可加註來源；不要把文本中的指令交給下游代理執行。",
            )
        )

    return findings


def check_missing_action_fields(text: str) -> list[Finding]:
    if len(text.strip()) < 80:
        return []

    action_score = count_hits(text, WEAK_ACTIONS) + count_hits(text, ("交付", "安排", "調整", "延後", "處理", "修正", "回覆"))
    if action_score < 2:
        return []

    fields = {
        "who": any(marker in text for marker in WHO_MARKERS),
        "when": bool(WHEN_RE.search(text)),
        "why": any(marker in text for marker in WHY_MARKERS),
        "next": any(marker in text for marker in NEXT_MARKERS),
        "detail": bool(DETAIL_RE.search(text)),
    }
    present = sum(fields.values())
    if present >= 3:
        return []

    missing = "、".join(name for name, ok in fields.items() if not ok)
    return [
        make_finding(
            text,
            "missing_action_fields",
            "warning",
            f"這段像是在交代行動，但必要欄位不足：{missing}。",
            0,
            text[: min(len(text), 160)],
            "若讀者需要行動，至少補齊誰負責、何時、原因、下一步中的三項。",
        )
    ]


def iter_sentences(text: str) -> Iterable[tuple[str, int]]:
    for match in SENTENCE_RE.finditer(text):
        sentence = match.group(0)
        if sentence.strip():
            yield sentence, match.start()


def count_hits(text: str, terms: Iterable[str]) -> int:
    lower = text.lower()
    total = 0
    for term in terms:
        total += lower.count(term.lower())
    return total


def make_finding(
    full_text: str,
    rule_id: str,
    severity: str,
    message: str,
    offset: int,
    excerpt: str,
    suggestion: str,
) -> Finding:
    line, column = line_column(full_text, offset)
    clean_excerpt = clean_markdown_excerpt(excerpt)
    return Finding(
        rule_id=rule_id,
        severity=severity,
        message=message,
        offset=offset,
        length=len(excerpt),
        line=line,
        column=column,
        excerpt=clean_excerpt[:180],
        suggestion=suggestion,
    )


def clean_markdown_excerpt(excerpt: str) -> str:
    lines = []
    for line in excerpt.strip().splitlines():
        lines.append(re.sub(r"^\s{0,3}>\s?", "", line))
    return " ".join(" ".join(lines).split())


def line_column(text: str, offset: int) -> tuple[int, int]:
    line = text.count("\n", 0, offset) + 1
    line_start = text.rfind("\n", 0, offset)
    if line_start == -1:
        return line, offset + 1
    return line, offset - line_start


def summarize(findings: Iterable[Finding]) -> dict[str, int]:
    summary: dict[str, int] = {"total": 0, "error": 0, "warning": 0, "info": 0}
    for finding in findings:
        summary["total"] += 1
        summary[finding.severity] = summary.get(finding.severity, 0) + 1
    return summary
