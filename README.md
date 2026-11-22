# DevDocs Copilot

Trợ lý nghiên cứu kỹ thuật multi-agent (LangGraph + LangChain) với frontend React đơn giản.

```
guard_input → cache_lookup ─(hit)→ END
                 └→ planner → human_review [interrupt] → supervisor ⇄ researcher | doc_rag (CRAG) | code (MCP) | sql
                                                             └→ writer (stream token) → guard_output → END
```

| Chủ đề | Ở đâu |
|---|---|
| Multi-agent supervisor | `backend/app/graph.py` (`supervisor`, các worker) |
| Agentic / Corrective RAG | `backend/app/rag/crag.py`: retrieve → grade → rewrite → fallback web |
| GraphRAG (Neo4j) | `backend/app/rag/graphrag.py`, ingest qua `scripts/ingest.py` |
| Human-in-the-loop | `human_review` dùng `interrupt()`, UI cho sửa/duyệt/từ chối kế hoạch |
| Persistence + time-travel | `AsyncPostgresSaver` trong `main.py`; `/threads/{id}/history`, `/replay` |
| MCP | `agents/mcp_tools.py` (GitHub và filesystem server, qua `langchain-mcp-adapters`) |
| Streaming SSE | `RunManager` trong `main.py` (`updates` và `messages`) → `EventSource` trong `App.jsx` |
| Guardrails | `guardrails.py`: phát hiện injection (regex + LLM judge), ẩn PII, kiểm tra trích dẫn |
| Text-to-SQL | `agents/sql.py` trên `repo_stats.db` (chỉ đọc, chỉ cho SELECT, tự sửa lỗi) |
| Multimodal | `agents/vision.py`: ảnh từ Tavily hoặc URL ảnh người dùng nhập |
| LLMOps | Tracing LangSmith (biến môi trường), `prompts.py` lấy prompt từ Hub, `evals/run_eval.py`, `cache.py` (semantic cache) |
| Deploy | FastAPI + hàng đợi asyncio (semaphore), `Dockerfile`, `docker-compose.yml`, `langgraph.json` |

## Chạy

```bash
# 1. Hạ tầng
docker compose up -d postgres neo4j

# 2. Backend
cd backend
cp .env.example .env          # điền ANTHROPIC_API_KEY, OPENAI_API_KEY (embeddings), TAVILY_API_KEY, ...
python -m venv .venv && .venv/Scripts/activate   # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python scripts/seed_sql.py
python -m scripts.ingest      # index tài liệu FastAPI/NestJS vào PGVector và Neo4j
python run.py                 # http://localhost:8000

# 3. Frontend
cd ../frontend
npm install && npm run dev    # http://localhost:5173
```

Hoặc chạy tất cả bằng `docker compose up --build` (xem mục Deploy). Có thể dùng LangGraph Server thay cho FastAPI: `langgraph dev` (đọc `langgraph.json`).

Eval: `python -m evals.run_eval` (cần `LANGSMITH_API_KEY`).

## Deploy (VPS + Docker Compose)

Nginx (service `web`) phục vụ `frontend/dist` và chuyển `/api/*` sang backend (đã tắt buffering để SSE chạy được). Cấu hình nằm trong `nginx.conf`.

```bash
# Trên VPS (≥ 4GB RAM), đã cài Docker: curl -fsSL https://get.docker.com | sh
git clone <repo> app && cd app
cp backend/.env.example backend/.env      # điền key / cấu hình model
cd frontend && npm ci && npm run build && cd ..
docker compose up -d --build
docker compose exec backend python scripts/seed_sql.py
docker compose exec backend python -m scripts.ingest
# Mở http://<IP-VPS>
```

- Ollama chạy trên máy host: backend kết nối qua `OLLAMA_HOST=http://host.docker.internal:11434`. Trên Linux phải cho Ollama lắng nghe mọi địa chỉ (`OLLAMA_HOST=0.0.0.0`).
- Cập nhật code: `git pull && (cd frontend && npm run build) && docker compose up -d --build`.
- Bảo mật khi public:
  - Đổi mật khẩu Postgres và Neo4j.
  - Bỏ `ports` của `postgres`, `neo4j` và `backend` (chỉ mở cổng 80/443).
  - Thêm HTTPS (Certbot hoặc Caddy).
  - Giới hạn `allow_origins` trong `backend/app/main.py`.

## API

- `POST /runs {question, image_url?}` → `{thread_id}`
- `GET /runs/{thread_id}/stream` (SSE): các event `status`, `node`, `token`, `interrupt`, `done`, `error`
- `POST /runs/{thread_id}/resume {action: approve|reject, plan?}`
- `GET /threads/{thread_id}/history`, `POST /threads/{thread_id}/replay {checkpoint_id, update?}`

## Ghi chú

- Nếu không có `DATABASE_URL` thì dùng `InMemorySaver`. Nếu không có Tavily, Neo4j hoặc MCP thì agent tương ứng tự bỏ qua.
- Đổi model qua `LLM_MODEL` / `FAST_LLM_MODEL` (định dạng `provider:model`).
- Trên Windows, `run.py` dùng `SelectorEventLoop` vì psycopg async cần nó.

## Chạy miễn phí 100%

- LLM + embedding: [Ollama](https://ollama.com) chạy local. Tải model:
  `ollama pull qwen2.5:7b && ollama pull qwen2.5:3b && ollama pull qwen2.5vl:7b && ollama pull nomic-embed-text`
- Web search: DuckDuckGo (không cần API key). Muốn dùng Tavily: `SEARCH_PROVIDER=tavily` + `TAVILY_API_KEY`.
- Postgres/pgvector, Neo4j: self-host qua docker-compose. LangSmith tắt mặc định (prompt dùng bản local).
- Đổi model embedding thì phải chạy lại `python -m scripts.ingest`.
