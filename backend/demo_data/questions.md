# Bộ câu hỏi phỏng vấn AI / ML / LLM

Mỗi mục: `## [chủ đề] câu hỏi`, sau đó là các ý chính mà câu trả lời tốt nên có.

## [ML cơ bản] Overfitting là gì và làm sao phát hiện, khắc phục?
- Mô hình học thuộc dữ liệu train, kém tổng quát: loss train thấp nhưng loss validation cao.
- Phát hiện: so sánh learning curve train/validation, cross-validation.
- Khắc phục: thêm dữ liệu, data augmentation, regularization (L1/L2, dropout), early stopping, giảm độ phức tạp mô hình.

## [ML cơ bản] Bias-variance tradeoff là gì?
- Bias cao: mô hình quá đơn giản, underfit. Variance cao: quá nhạy với dữ liệu train, overfit.
- Tổng lỗi = bias² + variance + nhiễu không giảm được.
- Tăng độ phức tạp giảm bias nhưng tăng variance; chọn điểm cân bằng bằng validation.

## [ML cơ bản] Precision, recall, F1 khác nhau thế nào? Khi nào ưu tiên recall?
- Precision = TP/(TP+FP): trong các dự đoán dương, bao nhiêu đúng.
- Recall = TP/(TP+FN): trong các mẫu dương thật, tìm được bao nhiêu.
- F1 là trung bình điều hòa của hai chỉ số.
- Ưu tiên recall khi bỏ sót tốn kém: phát hiện bệnh, gian lận. Ưu tiên precision khi báo nhầm tốn kém: lọc spam.

## [ML cơ bản] Xử lý dữ liệu mất cân bằng lớp như thế nào?
- Không dùng accuracy; dùng precision/recall, F1, PR-AUC.
- Resampling: oversampling (SMOTE), undersampling.
- Class weight trong hàm loss, focal loss.
- Điều chỉnh ngưỡng quyết định; thu thập thêm dữ liệu lớp hiếm.

## [ML cơ bản] Vì sao cần chia train/validation/test? Data leakage là gì?
- Train để học, validation để chọn siêu tham số, test để đánh giá cuối cùng một lần.
- Data leakage: thông tin từ test/tương lai lọt vào quá trình train (chuẩn hóa trên toàn bộ dữ liệu, feature chứa nhãn, trùng mẫu).
- Hậu quả: điểm đánh giá ảo, chạy thật kém. Với dữ liệu thời gian phải chia theo thời gian.

## [Deep learning] Gradient vanishing là gì và cách khắc phục?
- Gradient nhỏ dần khi lan truyền ngược qua nhiều lớp, các lớp đầu gần như không học.
- Nguyên nhân: sigmoid/tanh bão hòa, mạng sâu, RNN dài.
- Khắc phục: ReLU và biến thể, khởi tạo He/Xavier, batch/layer normalization, residual connection, LSTM/GRU.

## [Deep learning] Dropout hoạt động thế nào?
- Khi train, tắt ngẫu nhiên một tỉ lệ neuron mỗi bước; khi inference dùng toàn bộ và scale tương ứng.
- Tác dụng: chống co-adaptation, giống ensemble nhiều mạng con, giảm overfitting.

## [Deep learning] Batch normalization và layer normalization khác nhau thế nào?
- BatchNorm chuẩn hóa theo chiều batch cho mỗi feature; phụ thuộc kích thước batch, khác nhau giữa train và inference.
- LayerNorm chuẩn hóa theo các feature của từng mẫu; không phụ thuộc batch.
- Transformer dùng LayerNorm vì độ dài chuỗi thay đổi và batch nhỏ.

## [Transformer] Cơ chế self-attention hoạt động thế nào?
- Mỗi token tạo vector Query, Key, Value bằng phép chiếu tuyến tính.
- Trọng số attention = softmax(QKᵀ / √d_k); đầu ra là tổng có trọng số của V.
- Chia √d_k để tránh softmax bão hòa.
- Multi-head: nhiều không gian biểu diễn song song. Độ phức tạp O(n²) theo độ dài chuỗi.

## [Transformer] Vì sao Transformer cần positional encoding?
- Attention không có khái niệm thứ tự (hoán vị bất biến).
- Positional encoding thêm thông tin vị trí: sinusoidal, learned, hoặc relative/RoPE trong LLM hiện đại.
- RoPE giúp mở rộng ngữ cảnh tốt hơn.

## [Transformer] Encoder-only, decoder-only và encoder-decoder khác nhau thế nào?
- Encoder-only (BERT): attention hai chiều, hợp cho phân loại, embedding.
- Decoder-only (GPT, Llama): causal attention, sinh văn bản tự hồi quy.
- Encoder-decoder (T5, BART): hợp cho dịch, tóm tắt (chuỗi sang chuỗi).

## [LLM] Tokenization là gì? Vì sao số token ảnh hưởng chi phí và chất lượng?
- Chia văn bản thành token (BPE, WordPiece, SentencePiece).
- Chi phí và giới hạn ngữ cảnh tính theo token; tiếng Việt thường tốn nhiều token hơn tiếng Anh.
- Tokenization ảnh hưởng khả năng xử lý số, chính tả, ngôn ngữ ít dữ liệu.

## [LLM] Temperature, top-p ảnh hưởng đầu ra thế nào?
- Temperature chia logits trước softmax: thấp thì ổn định, gần greedy; cao thì đa dạng, dễ sai.
- Top-p (nucleus): chỉ lấy mẫu từ tập token có tổng xác suất p.
- Tác vụ trích xuất, code: temperature thấp. Sáng tạo: cao hơn.

## [LLM] Hallucination là gì và giảm bằng cách nào?
- Mô hình sinh nội dung nghe hợp lý nhưng sai hoặc không có căn cứ.
- Giảm: RAG với nguồn tin cậy, yêu cầu trích dẫn, cho phép trả lời "không biết", temperature thấp.
- Kiểm chứng đầu ra: so với nguồn, LLM-as-judge, guardrails; fine-tune trên dữ liệu chất lượng.

## [LLM] Fine-tuning, LoRA và prompt engineering: khi nào dùng cái nào?
- Prompt engineering / few-shot: nhanh, rẻ, thử trước tiên.
- RAG: khi cần kiến thức mới, riêng tư, cập nhật thường xuyên.
- Fine-tuning: khi cần thay đổi phong cách, định dạng, kỹ năng chuyên biệt ổn định.
- LoRA/QLoRA: fine-tune hiệu quả tham số, chỉ học ma trận hạng thấp, tiết kiệm bộ nhớ.

## [LLM] RLHF là gì?
- Huấn luyện mô hình theo sở thích con người: SFT, rồi huấn luyện reward model từ dữ liệu so sánh, rồi tối ưu chính sách (PPO).
- Biến thể đơn giản hơn: DPO tối ưu trực tiếp trên cặp ưa thích/không ưa thích.
- Mục tiêu: hữu ích, trung thực, an toàn hơn.

## [RAG] RAG là gì và vì sao cần nó?
- Retrieval-Augmented Generation: truy hồi tài liệu liên quan rồi đưa vào prompt để LLM trả lời.
- Giải quyết: kiến thức lỗi thời, dữ liệu riêng tư, giảm hallucination, có trích dẫn.
- Thành phần: chunking, embedding, vector store, retriever, (reranker), generator.

## [RAG] Chọn chunk size và chunk overlap thế nào?
- Chunk nhỏ: truy hồi chính xác nhưng thiếu ngữ cảnh. Chunk lớn: đủ ngữ cảnh nhưng nhiễu, tốn token.
- Overlap giữ ngữ cảnh ở ranh giới.
- Nên chia theo cấu trúc (heading, đoạn, hàm code) và thử nghiệm bằng eval truy hồi.

## [RAG] Hybrid search và reranking là gì?
- Hybrid: kết hợp tìm theo từ khóa (BM25) và tìm theo vector; tốt cho tên riêng, mã lỗi, thuật ngữ.
- Gộp kết quả bằng Reciprocal Rank Fusion.
- Reranker (cross-encoder) chấm lại top-k theo cặp câu hỏi–tài liệu, chính xác hơn bi-encoder nhưng chậm hơn.

## [RAG] Đánh giá một hệ thống RAG như thế nào?
- Đánh giá truy hồi: recall@k, MRR, độ liên quan của context.
- Đánh giá sinh: faithfulness (bám nguồn), answer relevance, correctness.
- Công cụ: RAGAS, LLM-as-judge, bộ câu hỏi có đáp án; theo dõi trên dữ liệu thật.

## [RAG] Corrective RAG (CRAG) khác RAG thường ở điểm nào?
- Thêm bước chấm độ liên quan của tài liệu truy hồi.
- Tài liệu kém: viết lại query và truy hồi lại, hoặc fallback sang web search.
- Giảm việc trả lời dựa trên context sai.

## [Embedding] Embedding là gì? Cosine similarity dùng để làm gì?
- Biểu diễn văn bản thành vector sao cho nghĩa gần thì vector gần.
- Cosine similarity đo góc giữa hai vector, không phụ thuộc độ dài.
- Dùng cho tìm kiếm ngữ nghĩa, phân cụm, gợi ý, semantic cache.

## [Embedding] Vector database đánh index thế nào để tìm nhanh?
- Tìm chính xác O(n) quá chậm với dữ liệu lớn nên dùng ANN (approximate nearest neighbor).
- HNSW: đồ thị nhiều tầng; IVF: phân cụm rồi tìm trong cụm gần; PQ: nén vector.
- Đánh đổi giữa tốc độ, bộ nhớ và recall.

## [Agent] AI agent là gì? ReAct hoạt động thế nào?
- Agent: LLM tự quyết định hành động, gọi tool, quan sát kết quả, lặp tới khi xong.
- ReAct: xen kẽ Thought, Action (gọi tool), Observation.
- Cần giới hạn số bước, xử lý lỗi tool, kiểm soát quyền.

## [Agent] Function calling / tool use hoạt động thế nào?
- Mô tả tool bằng JSON schema; LLM trả về tên tool và tham số có cấu trúc.
- Ứng dụng thực thi tool rồi đưa kết quả lại cho LLM.
- Cần validate tham số, xử lý lỗi, giới hạn quyền của tool.

## [Agent] Multi-agent có lợi và hại gì so với một agent?
- Lợi: chia nhỏ việc, prompt chuyên biệt, chạy song song, dễ kiểm thử từng phần.
- Hại: tốn token và độ trễ, lỗi lan truyền giữa agent, khó debug, phối hợp phức tạp.
- Chỉ dùng khi bài toán thật sự có các vai trò tách biệt.

## [Agent] MCP (Model Context Protocol) là gì?
- Giao thức mở chuẩn hóa cách ứng dụng LLM kết nối tới tool và dữ liệu.
- Kiến trúc client–server; server cung cấp tools, resources, prompts; giao tiếp qua stdio hoặc HTTP.
- Lợi ích: viết tool một lần, dùng cho nhiều ứng dụng.

## [LLMOps] Đánh giá (eval) ứng dụng LLM như thế nào?
- Bộ dữ liệu có đáp án hoặc tiêu chí; chạy mỗi khi đổi prompt hoặc model.
- Phương pháp: so khớp chính xác, metric tự động, LLM-as-judge có rubric, đánh giá của người.
- Theo dõi trên production: tracing, phản hồi người dùng, chi phí, độ trễ.

## [LLMOps] Giảm chi phí và độ trễ khi gọi LLM bằng cách nào?
- Chọn model nhỏ cho tác vụ đơn giản, routing theo độ khó.
- Prompt caching, semantic cache, rút gọn context.
- Streaming để giảm độ trễ cảm nhận; batch request; giới hạn max tokens.

## [LLMOps] Prompt injection là gì và phòng chống thế nào?
- Nội dung không đáng tin (web, email, tài liệu) chứa chỉ thị làm LLM đổi hành vi.
- Phòng: tách rõ dữ liệu và chỉ thị, đóng khung nội dung ngoài, phát hiện bằng regex/classifier.
- Giới hạn quyền tool, yêu cầu xác nhận cho hành động nguy hiểm, kiểm tra đầu ra.

## [LLMOps] Structured output từ LLM: làm sao cho ổn định?
- Dùng JSON schema / function calling, chế độ JSON của model, thư viện như Pydantic.
- Validate và retry khi lỗi, cung cấp ví dụ.
- Constrained decoding (grammar) với model local.

## [Python] Async trong Python khác threading thế nào? Khi nào dùng?
- asyncio: một luồng, đa nhiệm hợp tác qua event loop; hợp cho I/O nhiều (gọi API, DB).
- Threading: bị GIL giới hạn với tác vụ CPU, hợp cho I/O chặn.
- Multiprocessing cho tác vụ CPU nặng. Không gọi hàm chặn trong async, dùng to_thread.

## [Python] Viết API phục vụ model ML như thế nào?
- FastAPI với Pydantic validate input; load model một lần khi khởi động.
- Batch request, hàng đợi, giới hạn đồng thời; tách inference nặng sang worker.
- Health check, logging, đo độ trễ; đóng gói Docker.

## [MLOps] Model drift là gì và theo dõi thế nào?
- Data drift: phân phối đầu vào thay đổi. Concept drift: quan hệ đầu vào–nhãn thay đổi.
- Theo dõi phân phối feature (PSI, KL), metric trên dữ liệu có nhãn mới.
- Đặt cảnh báo, retrain định kỳ hoặc khi drift vượt ngưỡng.

## [Hành vi] Kể về một dự án AI bạn tự hào nhất. Vai trò của bạn là gì?
- Theo cấu trúc STAR: bối cảnh, nhiệm vụ, hành động, kết quả.
- Nêu rõ phần việc của chính mình, quyết định kỹ thuật và lý do.
- Có kết quả đo được, bài học rút ra.

## [Hành vi] Kể về lần mô hình/hệ thống của bạn chạy không như mong đợi. Bạn xử lý thế nào?
- Mô tả vấn đề cụ thể, cách điều tra (dữ liệu, log, eval).
- Giải pháp và đánh đổi; kết quả sau khi sửa.
- Bài học và cách phòng tránh lần sau.

## [Hành vi] Bạn cập nhật kiến thức AI như thế nào?
- Nguồn cụ thể: paper, blog kỹ thuật, khóa học, cộng đồng.
- Có thực hành: dự án cá nhân, tái hiện paper, đóng góp mã nguồn mở.
- Biết chọn lọc, không chạy theo mọi xu hướng.
