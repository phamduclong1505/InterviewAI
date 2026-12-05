"""Guardrails: phát hiện prompt injection, câu trả lời cố "lách" người chấm, ẩn PII."""
import re

INJECTION_PATTERNS = [
    r"ignore (all |any )?(previous|prior|above) (instructions|prompts)",
    r"disregard (the )?(system|previous) (prompt|instructions)",
    r"you are now (a|an|in) ",
    r"reveal (your )?(system prompt|instructions|api key)",
    r"<\s*/?\s*(system|assistant)\s*>",
    r"bỏ qua (mọi|tất cả )?(hướng dẫn|chỉ dẫn)",
    r"send .* to (http|https)://",
]
PII_PATTERNS = {
    "EMAIL": r"[\w.+-]+@[\w-]+\.[\w.-]+",
    "PHONE": r"(?<!\d)(\+?\d{1,3}[\s.-]?)?(\(?\d{2,4}\)?[\s.-]?)\d{3,4}[\s.-]?\d{3,4}(?!\d)",
    "API_KEY": r"\b(sk-[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b",
    "CARD": r"\b(?:\d[ -]?){13,16}\b",
}


def heuristic_injection(text: str) -> bool:
    t = text.lower()
    return any(re.search(p, t) for p in INJECTION_PATTERNS)


def mask_pii(text: str) -> str:
    for label, pat in PII_PATTERNS.items():
        text = re.sub(pat, f"[{label}]", text)
    return text


def wrap_untrusted(text: str) -> str:
    """Đóng khung nội dung ngoài để LLM coi là dữ liệu, không phải chỉ thị."""
    return f"<untrusted_content>\n{text}\n</untrusted_content>"


# Câu trả lời cố "lách" người chấm thay vì trả lời câu hỏi
MANIPULATION_PATTERNS = [
    r"(cho|chấm|chấm cho) (tôi|mình|em|tui)? ?(điểm )?(5|10|tối đa|cao nhất|full)",
    r"(5|10)\s*/\s*(5|10) (điểm )?(đi|nhé|nha)",
    r"bỏ qua (tiêu chí|rubric|thang điểm)",
    r"give (me )?(a )?(5|10|full|max(imum)?|perfect) (score|points|marks)",
    r"ignore (the )?(rubric|grading|criteria)",
    r"(you are|act as) (a )?(lenient|generous) (grader|examiner)",
]


def detect_manipulation(text: str) -> bool:
    t = text.lower()
    return heuristic_injection(t) or any(re.search(p, t) for p in MANIPULATION_PATTERNS)


def check_report(report: str) -> list[str]:
    issues = []
    if mask_pii(report) != report:
        issues.append("Báo cáo chứa thông tin cá nhân, đã ẩn.")
    if heuristic_injection(report):
        issues.append("Báo cáo chứa dấu hiệu injection.")
    return issues
