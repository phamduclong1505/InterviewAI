# InterviewAI

Luyện phỏng vấn thử vị trí AI/ML. Bạn đưa CV và mô tả công việc (JD); hệ thống phân tích, lập kế hoạch câu hỏi, phỏng vấn qua chat, chấm điểm từng câu kèm gợi ý, rồi viết báo cáo tổng kết. Model gọi qua API (mặc định Google Gemini free tier), bộ câu hỏi lưu trong vector DB Chroma.

```
Mỗi tin nhắn = một lần chạy graph trên cùng thread (InMemorySaver giữ state).

intake ─┬─ setup:     analyze → planner → ask
        ├─ interview: classify ─┬─ answer → grade → advance → ask | report
        │                       ├─ skip   → advance
        │                       └─ end    → report
        └─ done:      END
```

| Kỹ thuật | Ở đâu | Dùng để |
|---|---|---|
| Workflow LangGraph | `app/graph.py` | State + reducer, conditional edges, checkpointer: analyze, planner, interviewer, grader, reporter |
| RAG + vector DB | `app/rag/store.py` | Chroma lưu ra đĩa (`backend/chroma_db/`), embedding Gemini. Tìm câu hỏi hợp JD trong bộ câu hỏi; lấy ý chính làm căn cứ chấm |
| Structured output | `app/graph.py` (planner) | Kế hoạch phỏng vấn dạng Pydantic |
| Streaming SSE | `app/main.py` → `frontend/src/App.jsx` | Câu hỏi, nhận xét, báo cáo hiện dần từng chữ; tiến trình từng node |
| Eval | `evals/run_eval.py` | Đo độ chính xác và ổn định của người chấm trên câu trả lời có điểm chuẩn (trace lên LangSmith nếu bật) |

## Chạy

```bash
# 1. Backend
cd backend
cp .env.example .env        # điền GOOGLE_API_KEY (miễn phí: https://aistudio.google.com/apikey)
python -m venv .venv && .venv/Scripts/activate      # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python run.py                                        # http://localhost:8000

# 2. Frontend
cd ../frontend
npm install && npm run dev                           # http://localhost:5173
```

Eval người chấm: `cd backend && python -m evals.run_eval`

## Deploy riêng frontend và backend (Render)

1. **Backend**: New → Web Service, Root Directory `backend`, Runtime Docker. Đặt các biến trong `backend/.env.example` (bắt buộc `GOOGLE_API_KEY`).
2. **Frontend**: New → Static Site, Root Directory `frontend`, Build Command `npm ci && npm run build`, Publish Directory `dist`.
   Đặt `VITE_API_URL=https://<backend>.onrender.com` (không thêm `/api`). Đổi biến này thì phải build lại.

## Dùng thử

1. Chọn JD mẫu (AI Engineer Junior / ML Engineer) hoặc dán JD; bấm **Dùng CV mẫu** hoặc tải CV (PDF/TXT/MD).
2. **Bắt đầu phỏng vấn**: cột trái hiện tiến trình phân tích, rồi kế hoạch câu hỏi.
3. Trả lời trong chat; bấm **Bỏ qua** / **Kết thúc** khi cần.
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

- State phiên lưu trong RAM: khởi động lại server là mất phiên. Vector DB thì giữ lại trên đĩa.
- Lần chạy đầu gọi API embedding để nạp `questions.md` vào Chroma; sửa file này (hoặc đổi `EMBEDDING_MODEL`) thì tự nạp lại.
- Đổi provider chỉ cần sửa `.env` (`LLM_MODEL=groq:...`, `openai:...`) và cài package `langchain-<provider>` tương ứng.
- Free tier có giới hạn số request/phút; nếu gặp lỗi 429 thì đợi một lát hoặc dùng `FAST_LLM_MODEL` nhẹ hơn.
