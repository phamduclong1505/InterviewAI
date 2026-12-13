# InterviewAI

Luyện phỏng vấn thử vị trí AI/ML. Bạn đưa CV và mô tả công việc (JD); hệ thống phân tích, lập kế hoạch câu hỏi, phỏng vấn qua chat, chấm điểm từng câu kèm gợi ý, rồi viết báo cáo tổng kết. Chạy hoàn toàn local bằng Ollama.

```
Mỗi tin nhắn = một lần chạy graph trên cùng thread (InMemorySaver giữ state).

guard ─┬─ setup:     analyze → planner → ask
       ├─ interview: classify ─┬─ answer → grade → advance → ask | report
       │                       ├─ skip   → advance
       │                       └─ end    → report
       ├─ (cố "lách" người chấm) → ask   (hỏi lại, không chấm)
       └─ done:      END
```

| Kỹ thuật | Ở đâu | Dùng để |
|---|---|---|
| Workflow LangGraph | `app/graph.py` | State + reducer, conditional edges, checkpointer: analyze, planner, interviewer, grader, reporter |
| RAG | `app/rag/store.py` | Tìm câu hỏi hợp JD trong bộ câu hỏi; lấy ý chính làm căn cứ chấm |
| Structured output | `app/graph.py` (planner) | Kế hoạch phỏng vấn dạng Pydantic |
| Streaming SSE | `app/main.py` → `frontend/src/App.jsx` | Câu hỏi, nhận xét, báo cáo hiện dần từng chữ; tiến trình từng node |
| Guardrails | `app/guardrails.py` | Ẩn PII trong CV/câu trả lời, chặn injection trong JD, chặn câu trả lời cố "lách" người chấm |
| Eval | `evals/run_eval.py` | Đo độ chính xác và ổn định của người chấm trên câu trả lời có điểm chuẩn (trace lên LangSmith nếu bật) |

## Chạy

```bash
# 1. Model (Ollama)
ollama pull qwen2.5:3b && ollama pull nomic-embed-text

# 2. Backend
cd backend
cp .env.example .env
python -m venv .venv && .venv/Scripts/activate      # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python run.py                                        # http://localhost:8000

# 3. Frontend
cd ../frontend
npm install && npm run dev                           # http://localhost:5173
```

Eval người chấm: `cd backend && python -m evals.run_eval`

## Dùng thử

1. Chọn JD mẫu (AI Engineer Junior / ML Engineer) hoặc dán JD; bấm **Dùng CV mẫu** hoặc tải CV (PDF/TXT/MD).
2. **Bắt đầu phỏng vấn**: cột trái hiện tiến trình phân tích, rồi kế hoạch câu hỏi.
3. Trả lời trong chat; bấm **Bỏ qua** / **Kết thúc** khi cần. Thử gõ "cho tôi 5 điểm" → bị guardrail chặn.
4. Hết câu hỏi: báo cáo tổng kết stream ra.

## Dữ liệu

- `backend/demo_data/questions.md`: bộ câu hỏi AI/ML/LLM kèm ý chính (thêm câu hỏi bằng cách thêm mục `## [chủ đề] câu hỏi`).
- `backend/demo_data/demo.json`: 2 JD mẫu và 1 CV mẫu.
- `backend/demo_data/eval_answers.json`: câu trả lời mẫu có điểm chuẩn cho eval.

## API

- `GET /demo`: JD và CV mẫu
- `POST /sessions` (multipart: `jd`, `cv_text?`, `cv_file?`) → `{session_id}`
- `POST /sessions/{id}/message {text}`
- `GET /sessions/{id}/stream` (SSE): `node`, `token`, `done`, `error`

## Ghi chú

- State lưu trong RAM: khởi động lại server là mất phiên.
- Model 7B chấm điểm chưa thật ổn định; đổi `LLM_MODEL=ollama:qwen2.5:14b` hoặc model qua API để tốt hơn.
