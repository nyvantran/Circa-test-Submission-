# Bài thực hành trực tuyến — A02

Repository này chứa bài làm hoàn chỉnh cho cả 3 bài trong [A02/DE_BAI.md](A02/DE_BAI.md), sử dụng Python (`Python 3.14.10`).

## Cấu trúc dự án

```text
.
├── A02/                     # Đề bài và dữ liệu đầu vào gốc (giữ nguyên)
│   ├── DE_BAI.md
│   ├── orders.csv
│   ├── report.txt
│   ├── sample_v1.json
│   ├── sample_v2.json
│   └── starter.py
├── bai1.py                  # Bài 1: lọc đơn hàng & báo cáo doanh thu
├── clean.csv                # Bài 1: các đơn hợp lệ
├── excluded.csv             # Bài 1: các đơn bị loại và lý do
├── summary.json             # Bài 1: tổng hợp doanh thu
├── report_bai1.txt          # Bài 1: bản trả lời các câu hỏi (đã đồng bộ)
├── v1.py                    # Bài 2 (v1): chương trình tính thanh toán đơn hàng
├── v2.py                    # Bài 3 (v2): chương trình tính thanh toán hỗ trợ eligible
├── sample_v1_output.json    # Bài 2 (v1): kết quả chạy thực tế trên A02/sample_v1.json
├── sample_v2_output.json    # Bài 3 (v2): kết quả chạy thực tế trên A02/sample_v2.json
├── tests/
│   ├── test_v1.py           # Bộ kiểm thử tự động v1 (unittest)
│   └── test_v2.py           # Bộ kiểm thử tự động v2 & đối chiếu tương thích v1/v2
└── README.md                # Tài liệu tổng hợp theo từng bài, hướng dẫn & kết quả
```

---

## Bài 1 — Kiểm tra đơn hàng và sửa báo cáo (`bai1.py`)

### 1. Hướng dẫn chạy & tệp đầu ra

Chạy pipeline xử lý [A02/orders.csv](A02/orders.csv) (yêu cầu thư viện `pandas`):

```powershell
python bai1.py
```

Chương trình đọc theo thứ tự dòng, áp dụng ưu tiên loại bỏ `DUPLICATE` → `STATUS` → `MISSING_AMOUNT` → `NEGATIVE_AMOUNT` → `CURRENCY`, quy đổi `1 USD = 24,200 VND` (giữ nguyên đơn hợp lệ có giá trị `0`), và xuất 3 tệp:
- [clean.csv](clean.csv): `order_id,customer_id,revenue_vnd`
- [excluded.csv](excluded.csv): `row,order_id,reason`
- [summary.json](summary.json): `valid_orders`, `revenue_vnd`, `revenue_by_customer`

### 2. Kết quả tổng hợp thực tế

**Đối chiếu Báo cáo nháp và Kết quả sau làm sạch:**

| Chỉ tiêu | Báo cáo nháp ([A02/report.txt](A02/report.txt)) | Kết quả sau làm sạch ([summary.json](summary.json)) |
| --- | --- | --- |
| Số dòng / đơn được tính | `50` dòng | `20` đơn hợp lệ (`30` dòng bị loại) |
| Tổng doanh thu | `22,150,144` VND (cộng trực tiếp cột `amount`) | **`9,672,400` VND** |
| Phân loại dòng bị loại ([excluded.csv](excluded.csv)) | Không lọc | `22 STATUS`, `5 DUPLICATE`, `1 MISSING_AMOUNT`, `1 NEGATIVE_AMOUNT`, `1 CURRENCY` |

**Doanh thu theo khách hàng từ [summary.json](summary.json) (sắp xếp giảm dần):**

| Mã khách hàng | Số đơn hợp lệ | Doanh thu (VND) |
| --- | ---: | ---: |
| **`C07`** | `3` (`O006`, `O013`, `O020`) | **`2,002,400`** |
| `C03` | `4` (`O030`, `O044`, `O002`, `O037`) | `1,870,000` |
| `C02` | `4` (`O008`, `O043`, `O036`, `O001`) | `1,860,000` |
| `C01` | `3` (`O014`, `O007`, `O042`) | `1,210,000` |
| `C04` | `2` (`O038`, `O031`) | `1,130,000` |
| `C06` | `2` (`O026`, `O019`) | `1,060,000` |
| `C05` | `2` (`O032`, `O025`) | `540,000` |
| **Tổng cộng** | **`20`** | **`9,672,400`** |

### 3. Trả lời các câu hỏi Bài 1

*(Nội dung tổng hợp từ [report_bai1.txt](report_bai1.txt) sau khi đối chiếu với dữ liệu đầu ra)*

#### (a) Sai sót trong báo cáo nháp (`A02/report.txt`)
- **Sai số đơn hợp lệ và tổng doanh thu**: Báo cáo nháp ghi nhận cả `50` dòng (`22,150,144` VND) vì cộng trực tiếp cột `amount` trên file gốc mà không loại `30` dòng không hợp lệ.
- **Sai kết luận kinh doanh**: Nhận định *"khách hàng có doanh thu cao nhất là khách hàng có lợi nhuận cao nhất; nên cấp toàn bộ ngân sách ưu đãi cho khách hàng đó"* là không hợp lý vì doanh thu và lợi nhuận hoàn toàn khác nhau. Một khách hàng có thể có doanh thu cao nhưng chi phí phục vụ, hoàn/hủy, giao hàng hoặc giá vốn cao khiến lợi nhuận thực tế thấp; ngoài ra việc dồn 100% ngân sách ưu đãi cho một khách hàng tiềm ẩn rủi ro tập trung và thiếu hiệu quả.

#### (b) Khách hàng có doanh thu cao nhất
- Khách hàng có doanh thu cao nhất là **`C07`** với **`2,002,400` VND** (gồm 3 đơn hợp lệ: `O006` = `532,400` VND, `O013` = `760,000` VND và `O020` = `710,000` VND).

#### (c) Khả năng xác định lợi nhuận, phân bổ ngân sách & dữ liệu cần thêm
- **Với dữ liệu hiện tại, chưa thể xác định lợi nhuận và cũng chưa đủ cơ sở phân bổ ngân sách ưu đãi.**
- **Dữ liệu cần bổ sung**:
  - Dữ liệu chi phí: giá vốn hàng bán (COGS) theo sản phẩm/đơn hàng, chi phí lương/nhân sự, chi phí vận hành, phí giao hàng, chi phí khuyến mãi/voucher đã cấp và chi phí chăm sóc khách hàng.


#### (d) Cách đối chiếu kết quả
- Khôi phục và hợp nhất lại danh sách `order_id` cùng số dòng (`row`) từ [clean.csv](clean.csv) (`20` dòng) và [excluded.csv](excluded.csv) (`30` dòng) để đối khớp 1-1 với đủ `50` dòng dữ liệu của [A02/orders.csv](A02/orders.csv).
- Kiểm tra chéo tính toàn vẹn: không có `order_id` trùng lặp trong `clean.csv`, không có `row` trùng lặp trong `excluded.csv`, và tổng `revenue_vnd` trong `clean.csv` bằng tổng các giá trị `revenue_by_customer` cũng như `revenue_vnd` trong [summary.json](summary.json) (`9,672,400` VND).

---

## Bài 2 — Tính thanh toán đơn hàng (Phiên bản v1 — `v1.py`)

### 1. Quy tắc tính toán & kiểm tra đầu vào

- **Yêu cầu đầu vào mỗi đơn (JSON object)**:
  - `id`: chuỗi khác rỗng (`str`, `id != ""`).
  - `subtotal`, `shipping`: số nguyên (`type(value) is int`) trong khoảng `[0, 1_000_000_000]`. Loại bỏ `bool` (`True`/`False`), chuỗi, `null` (`None`), số thực (`float`, kể cả `100.0` hay `0.0`), mảng/object và số ngoài khoảng.
  - Các trường dư thừa khác được bỏ qua.
  - Nếu phần tử không hợp lệ (hoặc không phải JSON object), trả về đúng 2 khóa `{"id": <id hoặc null>, "error": "INVALID_INPUT"}` và tiếp tục xử lý các phần tử còn lại trong mảng.
- **Công thức tính (đơn vị VND, số học số nguyên)**:
  - `automatic_discount`: nếu `subtotal > 440_000`, giảm 10% `subtotal` làm tròn xuống `(subtotal * 10) // 100`, tối đa `75_000`; ngược lại `0`. Không giảm trên `shipping`.
  - `voucher_discount`: luôn bằng `0`.
  - `shipping` (sau miễn giảm): nếu `subtotal >= 960_000` (tính trên `subtotal` **trước giảm**) thì bằng `0`; ngược lại giữ nguyên `shipping` đầu vào.
  - `total = subtotal - automatic_discount - voucher_discount + shipping`.

### 2. Hướng dẫn chạy v1

Chương trình `v1.py` chỉ dùng thư viện chuẩn Python.

- **Chạy bằng file đầu vào:**
  ```powershell
  python v1.py A02/sample_v1.json
  ```
- **Chạy qua `stdin` (PowerShell / Bash):**
  ```powershell
  Get-Content A02/sample_v1.json -Raw | python v1.py
  ```
  ```bash
  python v1.py < A02/sample_v1.json
  ```

### 3. Kết quả chạy thực tế v1

Kết quả chạy `python v1.py A02/sample_v1.json` (và qua `stdin`) được lưu tại [sample_v1_output.json](sample_v1_output.json):

```json
[
  {
    "id": "S1",
    "automatic_discount": 0,
    "voucher_discount": 0,
    "shipping": 30000,
    "total": 30000
  },
  {
    "id": "S2",
    "automatic_discount": 0,
    "voucher_discount": 0,
    "shipping": 30000,
    "total": 30001
  },
  {
    "id": "S3",
    "automatic_discount": 0,
    "voucher_discount": 0,
    "shipping": 30000,
    "total": 469999
  }
]
```

---

## Bài 3 — Bổ sung trường `eligible` (Phiên bản v2 — `v2.py`)

### 1. Giải thích phần đã thay đổi từ v1 sang v2

Phiên bản [v2.py](v2.py) được xây dựng độc lập (giữ nguyên [v1.py](v1.py)) để bổ sung trường `eligible` theo yêu cầu mới:

| Thành phần / Quy tắc | Phiên bản v1 (`v1.py`) | Phiên bản v2 (`v2.py`) |
| --- | --- | --- |
| Trường đầu vào bắt buộc | `id`, `subtotal`, `shipping` | `id`, `subtotal`, `shipping`, **`eligible`** |
| Kiểm tra hợp lệ `eligible` | Không áp dụng | `is_valid_eligible`: số nguyên thuần (`type(value) is int`) trong `[0, subtotal]` |
| Điều kiện giảm giá tự động | `subtotal > 440_000` | **`eligible > 440_000`** |
| Mức giảm tự động (làm tròn xuống, trần 75k) | `min((subtotal * 10) // 100, 75_000)` | **`min((eligible * 10) // 100, 75_000)`** |
| Miễn phí giao hàng (`shipping = 0`) | `subtotal >= 960_000` | **Giữ nguyên** trên `subtotal` đầy đủ (`subtotal >= 960_000`) |
| `voucher_discount` | Luôn bằng `0` | **Giữ nguyên** luôn bằng `0` |
| Tổng thanh toán (`total`) | `subtotal - automatic_discount - voucher_discount + shipping` | **Giữ nguyên** trên `subtotal` đầy đủ |

- Nếu thiếu `eligible`, `eligible < 0`, `eligible > subtotal`, hoặc `eligible` là boolean / chuỗi / `null` / số thực / mảng / object, đơn hàng trả về `{"id": <id>, "error": "INVALID_INPUT"}` và tiếp tục xử lý các phần tử còn lại.
- Khi `eligible == subtotal`, mọi phép kiểm tra ngưỡng, mức giảm và tổng thanh toán của `v2.py` cho kết quả **giống hệt** `v1.py` (đã được kiểm chứng trực tiếp bằng ca kiểm thử đối chiếu tự động `test_v1_v2_parity_when_eligible_equals_subtotal`).

### 2. Hướng dẫn chạy v2

Chương trình `v2.py` chỉ dùng thư viện chuẩn Python.

- **Chạy bằng file đầu vào:**
  ```powershell
  python v2.py A02/sample_v2.json
  ```
- **Chạy qua `stdin` (PowerShell / Bash):**
  ```powershell
  Get-Content A02/sample_v2.json -Raw | python v2.py
  ```
  ```bash
  python v2.py < A02/sample_v2.json
  ```

### 3. Kết quả chạy thực tế v2

Kết quả chạy `python v2.py A02/sample_v2.json` (và qua `stdin`) được lưu tại [sample_v2_output.json](sample_v2_output.json):

```json
[
  {
    "id": "S1",
    "automatic_discount": 0,
    "voucher_discount": 0,
    "shipping": 30000,
    "total": 30000
  },
  {
    "id": "S2",
    "automatic_discount": 0,
    "voucher_discount": 0,
    "shipping": 30000,
    "total": 30001
  },
  {
    "id": "S3",
    "automatic_discount": 0,
    "voucher_discount": 0,
    "shipping": 30000,
    "total": 469999
  }
]
```

---

## Kiểm thử tự động (Bài 2 & Bài 3)

Chạy toàn bộ bộ kiểm thử cho cả hai phiên bản bằng `unittest`:

```powershell
python -m unittest discover -s tests -v
```

Phạm vi bao phủ:
- **v1 ([tests/test_v1.py](tests/test_v1.py) — 10 test methods)**:
  - Ca mẫu `A02/sample_v1.json` (`S1`, `S2`, `S3`).
  - Ngưỡng giảm `> 440_000`, làm tròn xuống `(subtotal * 10) // 100`, không giảm trên `shipping`, trần `75_000`.
  - Miễn phí giao hàng `subtotal >= 960_000` (trên `subtotal` trước giảm), giá trị biên `[0, 1_000_000_000]`.
  - Bỏ qua trường dư, `voucher_discount == 0`, kiểm tra chặt chẽ `INVALID_INPUT`, mảng hỗn hợp/rỗng và CLI (`subprocess`).
- **v2 ([tests/test_v2.py](tests/test_v2.py) — 8 test methods)**:
  - Ca mẫu `A02/sample_v2.json` (`S1`, `S2`, `S3`).
  - Đối chiếu tương thích ngược v1/v2 trên ma trận giá trị biên khi `eligible == subtotal`.
  - Các trường hợp `eligible < subtotal` (kiểm tra ngưỡng `440_000`, làm tròn xuống, trần `75_000` theo `eligible`).
  - Xác nhận miễn phí giao hàng `>= 960_000` và `total` vẫn dùng `subtotal` đầy đủ ngay cả khi `eligible` nhỏ hơn `440_000` hoặc bằng `0`.
  - Kiểm tra chặt chẽ `eligible` (thiếu trường, `< 0`, `> subtotal`, `bool`, `str`, `None`, `float`, container) cùng các lỗi kế thừa từ v1 và CLI (`subprocess`).

Kết quả chạy thực tế sau chỉnh sửa cuối: **18/18 test methods đạt (`OK`)**, exit code `0`.

---

## Giả định, giới hạn, cách kiểm tra & Ghi chú sử dụng AI

### Giả định & giới hạn
- **Giữ nguyên file đề gốc & tách biệt phiên bản**: `A02/orders.csv`, `A02/report.txt`, `A02/starter.py`, `A02/sample_v1.json`, `A02/sample_v2.json` và `v1.py` đều được giữ nguyên độc lập với `v2.py`.
- **Số học số nguyên chính xác (Bài 2 & 3)**: phép tính giảm 10% dùng `(amount * 10) // 100` thay vì `float`, tránh sai số biểu diễn dấu phẩy động.
- **Kiểm tra kiểu dữ liệu nghiêm ngặt (Bài 2 & 3)**: dùng `type(value) is int` để loại bỏ `bool` (vốn là lớp con của `int` trong Python) và mọi giá trị số thực JSON như `0.0`, `500000.0`.
- **Xử lý `id` độc lập (stateless) ở Bài 2 & 3**: mỗi đơn hàng được kiểm tra và tính toán độc lập; chương trình yêu cầu `id` là chuỗi khác rỗng và không từ chối `id` trùng lặp giữa các phần tử.
- **Hỗ trợ mã hóa UTF-8 / BOM**: hỗ trợ đọc file `utf-8-sig`, đọc `stdin` UTF-8 có/không có BOM và xuất `stdout` UTF-8 chuẩn trên Windows.

### Cách kiểm tra & đối chiếu tổng thể
1. **Bài 1**: chạy `python bai1.py` (trong `bai1.py` đã tích hợp bước đọc lại `clean.csv` và `excluded.csv` để đối chiếu không trùng `order_id`/`row` và khớp tổng `50` dòng của `A02/orders.csv`).
2. **Bài 2 & Bài 3**: chạy `python -m unittest discover -s tests -v` (`18/18` đạt), đồng thời chạy song song cả hai chế độ file và `stdin` cho `v1.py` và `v2.py` để đối chiếu với `sample_v1_output.json` và `sample_v2_output.json`.

### Ghi chú về việc sử dụng AI
- AI hỗ trợ rà soát đối chiếu số liệu Bài 1, lập kế hoạch triển khai, viết mã nguồn (`v1.py`, `v2.py`), xây dựng bộ kiểm thử tự động (`tests/test_v1.py`, `tests/test_v2.py`) và biên tập tài liệu `README.md`.
- Toàn bộ kết quả số liệu Bài 1 (`clean.csv`, `excluded.csv`, `summary.json`), kết quả mẫu Bài 2–3 (`sample_v1_output.json`, `sample_v2_output.json`) và 18 ca kiểm thử `unittest` đều được chạy thực thi trực tiếp bằng Python trên môi trường local và đối chiếu lại với từng yêu cầu của đề bài.
