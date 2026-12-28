<p align="center">
  <img src="frontend/public/logo.svg" alt="Logo InterviewAI" width="80" />
</p>

<h1 align="center">InterviewAI</h1>

<p align="center">Ứng dụng luyện phỏng vấn thử cho vị trí AI/ML</p>

InterviewAI đọc CV và mô tả công việc (JD) của bạn, lập kế hoạch câu hỏi, phỏng vấn qua chat, chấm điểm từng câu rồi viết báo cáo tổng kết. Giao diện và nội dung phỏng vấn bằng tiếng Việt.

## Tính năng

- **Hỏi sát CV và JD:** mỗi buổi mặc định 5 câu, gồm câu kỹ thuật, câu về dự án trong CV và câu hành vi.
- **Chấm từng câu:** thang điểm 1–5, kèm điểm tốt, phần còn thiếu và gợi ý trả lời tốt hơn.
- **Báo cáo cuối buổi:** bảng điểm, điểm mạnh, phần cần cải thiện và kế hoạch ôn tập.
- **Phản hồi trực tiếp:** câu hỏi, nhận xét và báo cáo hiện dần từng chữ, có hiển thị bước đang chạy.
- **Nhận nhiều dạng CV:** PDF, TXT, MD (tối đa 5 MB) hoặc dán nội dung. Có sẵn 2 JD và 1 CV mẫu để thử nhanh.

## Công nghệ

| Phần | Công nghệ |
|---|---|
| Frontend | React 18, Vite 5 |
| Backend | Python 3.12, FastAPI, Server-Sent Events (SSE) |
| Luồng AI | LangGraph, LangChain |
| Model | Google Gemini (mặc định), đổi được qua biến môi trường |
| Vector DB | Chroma |

## Cách hoạt động

Mỗi tin nhắn của người dùng là một lần chạy graph trên cùng một thread. Trạng thái phiên do checkpointer `InMemorySaver` giữ.

```
intake ─┬─ setup:     analyze → planner → ask
        ├─ interview: classify ─┬─ answer → grade → advance → ask | report
        │                       ├─ skip   → advance
        │                       └─ end    → report
        └─ done:      END
```

| Node | Nhiệm vụ |
|---|---|
| `analyze` | Phân tích CV và JD, tìm câu hỏi phù hợp trong bộ câu hỏi (RAG) |
| `planner` | Lập kế hoạch phỏng vấn bằng structured output (Pydantic) |
| `ask` | Đặt câu hỏi tiếp theo |
| `classify` | Phân loại tin nhắn: trả lời, bỏ qua hay kết thúc |
| `grade` | Chấm câu trả lời dựa trên ý chính lấy từ bộ câu hỏi |
| `advance` | Chuyển sang câu tiếp theo |
| `report` | Viết báo cáo tổng kết |

## Chạy trên máy

Cần Python 3.12, Node.js 20 và [Google AI Studio API key](https://aistudio.google.com/apikey).

```bash
# Backend: http://localhost:8000
cd backend
cp .env.example .env              # rồi điền GOOGLE_API_KEY
python -m venv .venv
source .venv/bin/activate         # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py
```

```bash
# Frontend: http://localhost:5173 (mở terminal khác)
cd frontend
npm install
npm run dev
```

Các biến cấu hình khác (model, số câu hỏi, Chroma, LangSmith) có chú thích trong [`backend/.env.example`](backend/.env.example). Tài liệu API: http://localhost:8000/docs.

## Deploy lên Render

Tạo hai service từ cùng một repo:

| | Backend | Frontend |
|---|---|---|
| Loại | Web Service (Docker) | Static Site |
| Root Directory | `backend` | `frontend` |
| Build Command | | `npm ci && npm run build` |
| Publish Directory | | `dist` |
| Biến môi trường | `GOOGLE_API_KEY` | `VITE_API_URL=https://<backend>.onrender.com` |

Đổi `VITE_API_URL` thì phải deploy lại frontend.

## Đánh giá người chấm

`cd backend && python -m evals.run_eval`: so điểm AI chấm với điểm chuẩn, đo độ ổn định và khả năng chống thao túng điểm.

## Giới hạn

- Phiên phỏng vấn lưu trong RAM, khởi động lại backend là mất.
- API chưa có đăng nhập và mở CORS cho mọi domain.
