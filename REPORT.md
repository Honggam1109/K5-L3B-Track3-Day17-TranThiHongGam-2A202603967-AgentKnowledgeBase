# Báo cáo Lab Day 17 — Agent Knowledge Base

> Kết quả chạy tại máy học viên ngày 01–02/12/2026. Các số liệu LLM dùng Claude CLI; token là ước lượng ký tự/4, giá là placeholder, không phải hóa đơn.

**Họ tên:** Tran Thi Hong Gam · **MSSV:** 2A202603967 · **Provider:** `claude-cli` · **Strong:** `claude-sonnet-5-5` · **Fast:** `claude-haiku-5-5`. Biến provider được đặt tạm trong PowerShell; không sửa `.env` và không dùng stub để chấm benchmark.

## 0. Đọc repo (mục 0.1)

1. Cùng 25 câu, cùng model strong và `generate`/prompt trả lời cho các hệ retrieval; closed-book cố ý không có context và có prompt riêng. Judge usage bị loại khỏi chi phí trả lời. `Usage` là thread-local; `imap` gộp counter worker về thread gọi dưới lock. Cache phát lại latency gốc. CLI không bảo đảm giới hạn `max_tokens`, nên đây là giới hạn của phép đo.
2. Metadata gồm `url`, `title`, `section`, `prev`, `next`, `links`, `symbols`; loader thêm `slug`, `markdown`. Graph dùng `next` cho NEXT, `links` cho LINKS_TO, `symbols` cho MENTIONS/MEMBER_OF. Agent dùng links/next để tìm trang liên quan; `prev` được giữ nhưng không trực tiếp dùng trong pipeline hiện tại.
3. Có single_hop (13), multi_hop (4), cross_component (3), aggregation (2), conflict (1), unanswerable (2). Dự đoán flat dễ bỏ sót multi_hop/cross_component và mâu thuẫn vì context rải nhiều trang; page recall chưa bảo đảm lấy đúng đoạn.

## 1. Khám phá corpus

| Section | Số trang |
|---|---|
| timeline-js | 24 |
| timeline-react | 21 |
| examples | 13 |
| features | 12 |
| installing | 10 |
| basics | 8 |
| best-practices | 7 |
| integrations | 6 |
| about | 5 |
| graph-nexus | 3 |
| site | 1 |
| **Tổng** | 110 |

- Trang dài nhất / ngắn nhất: `graph-nexus-timeline-js-api` (41 246 ký tự) / `examples-teammessages` (105 ký tự).
- Số cặp gần trùng (Jaccard shingle 5 từ ≥ 0,5): 17 cặp, 34 trang; 16 cặp khác section (`timeline-js` ↔ `timeline-react`).
- Top symbol (số trang): `Chart.load` 12, `Chart.layout` 10, `Chart.foreground` 8.
- Ghi chú: đã sửa lỗi của starter ở `kb/crawl.py` (`slug` sai trên Windows vì chỉ tách đường dẫn theo `/`).

Trang Timeline JS và React trùng nhau (cặp cao nhất 98%), nên top-6 có thể bị lặp nội dung. Câu q06 cần thông tin từ 2 trang, nên tìm một lần có thể bỏ sót trang hoặc lấy không đúng thông tin. PDF Export và Security nói ngược nhau về PDFKit, nên nếu chỉ lấy được một trang, người đọc có thể không biết tài liệu đang mâu thuẫn.

## 2. Chunking, BM25, flat RAG

| Câu hỏi | Gold page | `fixed` top-6 có gold? | `heading` top-6 có gold? |
|---|---|---|---|
| q01 | WebGL | 1/1 | 1/1 |
| q06 | Self Links + Centrality | 2/2 | 2/2 |
| q09 | Map mode + Combos | 1/2 | 1/2 |
| q10 | 3D + Map mode | 1/2 | 1/2 |
| q11 | PDF + Security + Third-party | 2/3 | 3/3 |
| q18 | Deprecation + Upgrading | 1/2 | 1/2 |

Trên 23 câu có gold: fixed lấy đủ trang ở **19/23**, heading **20/23**; recall trung bình **92,03% / 93,48%**. Breadcrumb giữ tên chủ đề cho đoạn ngắn như “Dependencies”, giúp q11 tìm được trang PDF; tokenizer giữ tên API đầy đủ và tách camelCase/dotted names để khớp cả tên hàm lẫn từ tự nhiên. Không bật embedding.

## 3. Agentic loop

| Câu | Số bước | Chuỗi hành động | Dừng vì |
|---|---|---|---|
| q01 (LLM thật) | 1 | answer | sufficient=true |
| q13 (LLM thật) | 2 | open_page(migration) → answer | đủ sau đọc trang |
| q17 (LLM thật) | 3 | search → search → search; added=3,2,0 | kẹt, không thêm evidence |
| q24 (LLM thật) | 4 | search × 4; added=1,3,2,3 | hết bước; từ chối trả lời |
| Outgoing links (LLM thật, ngoài benchmark) | 2 | follow_links(graph-nexus-integrations-third-party-libraries) → answer; added=1,0 | sufficient=true |

Không câu nào trong 25 câu tự chọn follow_links. Thí nghiệm bổ sung hỏi: “Which documentation page titles are in the outgoing links of graph-nexus-integrations-third-party-libraries (Platforms and Dependencies)? Inspect its link metadata rather than guessing from page content.” Agent thật tìm được Map Mode, PDF Export và Vue Reference (next page): **3 calls, 2.549/212 token**, không tính vào benchmark, không sửa questions.json. Lượt hỏi không cung cấp slug trước đó thất bại vì model đoán sai slug; tool trả rỗng và loop dừng an toàn. Trung bình benchmark agentic **2,28 calls** so với flat **1**, thêm **1,28 calls/câu**; input **2.297,32 vs 1.125,76**, output **175,44 vs 127,76**. q24/q25 đều từ chối; q25 dừng bước 2 vì không thêm hit mới.

## 4. Compiled wiki

- 110 trang → 22 topic; 16 duplicate khác section; lint thu 47 dòng (không đồng nghĩa 47 mâu thuẫn độc lập).
- Trích từ `data/wiki/export.md`: “CONFLICT: PDF export needs no dependency [graph-nexus-features-pdf-export] vs PDF chart export requires importing PDFKit, and optionally SVG-to-PDFKit [graph-nexus-about-security]”. Kiểm tra [PDF Export](data/raw/graph-nexus-features-pdf-export.md) mục Dependencies nói writer built in; [Security](data/raw/graph-nexus-about-security.md) nói phải import PDFKit; [Third-party](data/raw/graph-nexus-integrations-third-party-libraries.md) xác nhận dùng PDFKit. Mâu thuẫn có thật trong corpus.
- Index wiki: **132 calls, 229.861 / 77.945 token, 1.414,6 giây LLM, $0,6249 ước lượng**; gồm 110 fast notes + 22 strong compile.

## 5. Knowledge graph

| Loại node / quan hệ | Số lượng | Lớp |
|---|---|---|
| Page / Section / Symbol / Object | 110 / 11 / 266 / 12 | deterministic |
| Feature / Method / Option / Event | 172 / 72 / 149 / 30 | LLM |
| Library / Mode / Component / Value | 49 / 31 / 61 / 104 | LLM |
| IN_SECTION / NEXT / LINKS_TO | 110 / 95 / 347 | deterministic |
| MENTIONS / MEMBER_OF | 434 / 434 | deterministic |
| REQUIRES / CONFIGURED_BY / DEFAULT_IS / ALTERNATIVE_TO | 223 / 267 / 102 / 63 | LLM |
| REPLACED_BY / INCOMPATIBLE_WITH / IGNORES / PART_OF | 21 / 41 / 45 / 164 | LLM |
| MENTIONED_IN / RELATED | 1.213 / 748 | derived |

- Tổng **1.067 node / 4.307 cạnh**: deterministic 1.420, LLM 926, derived 1.961. MEMBER_OF có cạnh song song theo lần xuất hiện symbol trong metadata; không diễn giải 434 là số cặp symbol–object duy nhất.
- Trong 927 triple đầu ra: sai relation/head/tail **0/927**, sai evidence **1/927 = 0,108%**; giữ 926. Type ngoài vocabulary được chuẩn hóa Feature theo docstring. Evidence filter có fuzzy word overlap, không phải kiểm chứng ngữ nghĩa.
- Ba triple hữu ích: `map mode —INCOMPATIBLE_WITH→ 3D view` (3d-view); `PageRank —IGNORES→ Self Links` (self-links); `PDF export —REQUIRES→ PDFKit` (security), hữu ích lần lượt cho q10, q06, q11.
- Sai lọt lưới: `local time display —REQUIRES→ server-side time conversion` từ [Time Zones](data/raw/graph-nexus-features-time-zones.md). Nguồn chỉ **khuyến nghị** chuyển phía server và còn nêu phương án khác; quote đúng nhưng REQUIRES mạnh hơn bằng chứng.
- Index graph: **110 calls, 125.018 / 49.677 token, 891,1 giây LLM, $0,7468 ước lượng**. Đã cộng lại toàn bộ 110 cache entries sau lần build bị ngắt; không dùng riêng chi phí 20 trang chạy tiếp.

## 6. GraphRAG

- q11: subgraph có **208 node, 483 cạnh, 61 trang**, chứa đủ PDF Export, Security, Third-party; ngoài ra có Chart Export, API, WebGL, Map Mode, các trang cài đặt và Timeline. Flat top-6 gồm Third-party, Security, Architecture, graph-nexus, Chart Export, PDF Export, cũng đủ 3 gold pages nhưng không nhất thiết đúng đoạn Dependencies.
- Bỏ cutoff: **404 node, 1.207 cạnh, 102 trang**. Sau xếp hạng 40 facts và 6 passages, hai context **giống hệt nhau (10.820 ký tự)**; cache vì vậy trả cùng đáp án, không có cải thiện chất lượng ở q11. Đây là kết quả cho một câu, không khái quát cả corpus.

## 7. Benchmark

Đủ **6 × 25 = 150** kết quả; không lỗi. Bảng chính từ [benchmark](out/benchmark.md):

| system | accuracy | gold-page recall | latency (s) | LLM calls | tokens in / out | cost / q (USD) | errors |
|---|---|---|---|---|---|---|---|
| closed_book | 12% | 0% | 6,98 | 1,0 | 47 / 206 | 0,0021 | 0 |
| flat | 96% | 93% | 8,74 | 1,0 | 1126 / 128 | 0,0035 | 0 |
| agentic | 94% | 92% | 44,49 | 2,3 | 2297 / 175 | 0,0032 | 0 |
| wiki | 82% | 98% | 5,43 | 1,0 | 1603 / 110 | 0,0043 | 0 |
| graph | 82% | 93% | 5,66 | 1,0 | 2704 / 112 | 0,0065 | 0 |
| hybrid | 84% | 98% | 5,34 | 1,0 | 2795 / 119 | 0,0068 | 0 |

1. Single-hop: flat/agentic **100%**. Cross-component: flat/agentic **100%**; q14 các hệ index đều 0, trong khi flat/agentic giữ thông tin JS–React. Multi-hop: flat/wiki **100%**; q18 agentic 0,5, graph 0, hybrid 0,5. Aggregation: wiki **100%**, các hệ retrieval khác 75% (wiki đủ centrality ở q07). Conflict: wiki **100%**, hệ retrieval khác 50% (q11 nhờ dòng CONFLICT đã biên dịch). Unanswerable: mọi hệ retrieval **100%**, closed-book 75%. Không suy diễn thắng chung từ nhóm chỉ 1–4 câu. Nhóm bonus multi-hop+cross-component+conflict: flat 93,75%, graph/hybrid 68,75%; không đạt bonus graph thắng ≥15 điểm %.
2. Recall chỉ đo trang, không đo đủ mệnh đề. Flat q11 recall=1 nhưng score=0,5: chunk PDF trúng trang mà thiếu Dependencies. Wiki q05/q09 recall=1 nhưng score=0 vì notes/đoạn wiki không giữ thông tin bật selfLinks và trạng thái combo khi đổi mode. Ngược lại flat q09/q10/q18 recall=0,5 vẫn score=1 vì một trang đã chứa đủ câu trả lời. Vì vậy không dùng page recall làm đại diện duy nhất cho accuracy.
3. Với workload này: `N = ceil(index_cost / (flat_cost_per_q - indexed_cost_per_q))`, chỉ có nghiệm khi mẫu số dương. Flat **$0,0035292/câu**, wiki **$0,0043084**, graph **$0,0065312**, hybrid **$0,0067808**. Wiki/graph vừa tốn index ($0,6249/$0,7468), vừa đắt hơn lúc hỏi, nên **không hoà vốn** theo giả định giá này. Tổng token/câu tương ứng flat 1.253,52; wiki 1.713,24; graph 2.816,44: cũng không có tiết kiệm token để bù index.
4. Đối chiếu thủ công bởi trợ lý với nguồn/reference (học viên cần xác nhận trước khi nộp): flat q01 **1/1**, flat q06 **1/1**, flat q11 **0,5/0,5**, closed_book q17 **0,5/0,5**, closed_book q25 **0/0,5** (điểm đối chiếu / judge). Đồng ý **4/5 = 80%**. q25 dù thừa nhận thiếu tài liệu vẫn bịa ví dụ `new Nexus({apiKey:…})`; theo quy tắc unanswerable, không nên được 0,5. Cùng họ model có thể cùng bỏ sót lỗi hoặc ưu tiên phong cách quen thuộc; câu dài như closed-book q17/q25 chứa lời khuyên chung dễ được điểm phần dù không có chứng cứ SDK. Không sửa điểm benchmark sau đối chiếu.

5. Paired bootstrap: cùng chỉ số 25 câu được lấy lại có hoàn lại, **1.000 lần**, NumPy `default_rng(20261202)`, phân vị 2,5%/97,5%. Hiệu accuracy (hệ − flat), đơn vị điểm phần trăm: agentic **−2; CI [−6;0]**; wiki **−14; [−30;0]**; graph **−14; [−28;−4]**; hybrid **−12; [−22;−2]**. Hai CI đầu chứa 0: chưa đủ bằng chứng phân biệt. Hai CI sau loại 0 và nghiêng về flat trên mẫu này. Không có ngưỡng “chênh X% luôn có ý nghĩa”; 0,5 điểm của một câu đổi trung bình 2 điểm %, và CI phụ thuộc phân bố sai khác từng cặp câu.

Giới hạn: chỉ 25 câu, một lượt, judge cùng model; bootstrap không đo hết ngẫu nhiên của model hay sai lệch judge. Giá strong **2/10**, fast **0,1/0,5 USD/triệu token** là placeholder; token CLI là ước lượng, không phải usage API hoặc tiền thuê bao thực tế. CLI không áp trần output token như API. Latency agentic q21/q22 khoảng **410/411 giây** có timeout/retry; flat q12/q13 khoảng 41 giây, nên không diễn giải trung bình như tốc độ model thuần. Chi phí judge và các thí nghiệm riêng bị loại khỏi chi phí/câu; index time là tổng LLM time, không phải wall time song song.

## 8. Khuyến nghị

Với corpus SDK này, tôi chọn **flat BM25 heading** làm baseline: 96%, một call/câu và không có chi phí LLM index. Wiki hữu ích cho rà mâu thuẫn (q11) nhưng chưa thay thế baseline vì mất chi tiết ở q05/q09/q14. Graph/hybrid hiện đắt hơn và chưa tăng accuracy, nên chưa có lý do triển khai chỉ vì cấu trúc graph. Khi áp dụng thực tế cần tập câu lớn hơn và judge độc lập trước quyết định chi phí/chất lượng.

**Kiểm tra cuối:** 20/20 tests gốc pass, thêm kiểm tra trực tiếp fence/heading nhảy cấp/BM25 rỗng/agent dừng/parallel edges; không sửa tests hoặc questions. Không triển khai stretch ngoài yêu cầu. Chưa commit/push. Origin là repo cá nhân nhưng tên hiện có `K5-L3B-Track3-Day17-…`, chưa khớp nguyên mẫu `K5-L3-Track3-DAY17-…`; cần xác nhận quy ước với lớp. Chưa xác minh quyền truy cập của coach.
