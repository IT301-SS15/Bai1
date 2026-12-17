# Phân tích lỗi - QuoteCache (Xanh SM)

## 1. Chạy tay `quote` của mã hiện tại trên 4 lần hỏi giá đầu tiên

| Lần | Yêu cầu | Khóa (`int(distance_km)`) | Có gọi dịch vụ không? | Trạng thái `self._cache` sau khi chạy | Giá trả về |
|---|---|---|---|---|---|
| 1 | `quote(5.2, "Bike")` | `5` | Có (`5` chưa có trong `_cache`) | `{5: 35400}` | `35400` |
| 2 | `quote(5.2, "Car")` | `5` | Không (`5` đã có trong `_cache`) | `{5: 35400}` | `35400` |
| 3 | `quote(5.8, "Bike")` | `5` | Không (`5` đã có trong `_cache`) | `{5: 35400}` | `35400` |
| 4 | `quote(5.24, "Bike")` | `5` | Không (`5` đã có trong `_cache`) | `{5: 35400}` | `35400` |

## 2. Vì sao `Car 5.2 km` trả giá của `Bike`? Khóa thiếu thông tin gì? Vì sao không dùng `list` làm khóa?
- **Nguyên nhân:** `QuoteCache.quote` chỉ dùng `key = int(distance_km)` nên cả `Bike` và `Car` ở quãng đường `5.2 km` đều tạo ra chung một khóa là `5`. Lần gọi đầu tiên cho `Bike` đã lưu giá `35400` vào khóa `5`, nên lần gọi sau cho `Car` bị cache hit nhầm và trả về giá của `Bike`.
- **Khóa thiếu thông tin gì?** Khóa thiếu **loại xe (`vehicle`)** và **phần thập phân tới 0,1 km** của quãng đường.
- **Vì sao không dùng `list [quãng đường, loại xe]` làm khóa?** Vì `list` là kiểu dữ liệu có thể thay đổi (*mutable*) nên **không hashable**. Python yêu cầu khóa của `dict` phải hashable (như `tuple`), nếu dùng `list` sẽ phát sinh lỗi `TypeError: unhashable type: 'list'`.

## 3. Phân biệt `int(distance_km)` và `round(distance_km, 1)` với `5.2`, `5.24`, `5.8`, `5.25` km

| Quãng đường (`distance_km`) | `int(distance_km)` | `round(distance_km, 1)` |
|---|---|---|
| `5.2` | `5` | `5.2` |
| `5.24` | `5` | `5.2` |
| `5.8` | `5` | `5.8` |
| `5.25` | `5` | `5.2` (Python làm tròn chẵn - *round half to even*) |

- **Với `int(distance_km)`:** Cả 4 quãng đường (`5.2`, `5.24`, `5.8`, `5.25`) đều bị cắt bỏ phần thập phân nên **trùng nhau hoàn toàn** ở khóa `5`.
- **Với `round(distance_km, 1)`:** Các quãng đường `5.2`, `5.24`, `5.25` trùng nhau ở khóa `5.2`; còn `5.8` tách riêng thành khóa `5.8`.

## 4. Hậu quả nếu gọi dịch vụ với quãng đường gốc thay vì quãng đường đã làm tròn
Nếu gọi `self._service.price(distance_km, vehicle)` với quãng đường gốc (chưa làm tròn), giá lưu trong bộ nhớ đệm sẽ phụ thuộc vào **thứ tự khách hỏi giá đầu tiên** cho khóa đó (*cache poisoning / order dependency*).

**Ví dụ (loại xe `Car`, `surge = 1.0`):**
- **Thứ tự 1:** Khách hỏi `5.24 km` trước, sau đó hỏi `5.16 km`. Cả hai đều làm tròn về khóa `(5.2, "Car")`. Dịch vụ tính theo `5.24 km`: `round((20000 + 13600 * 5.24) / 100) * 100 = 91300`. Cả hai đều nhận `91300`.
- **Thứ tự 2:** Khách hỏi `5.16 km` trước, sau đó hỏi `5.24 km`. Dịch vụ tính theo `5.16 km`: `round((20000 + 13600 * 5.16) / 100) * 100 = 90200`. Cả hai đều nhận `90200`.

Cùng một khóa `(5.2, "Car")` nhưng lại cho ra hai mức giá khác nhau (`91300` và `90200`).

## 5. Vì sao `self._cache.clear` không xóa gì và Python không báo lỗi? Sửa thế nào?
- Trong Python, `self._cache.clear` không có dấu ngoặc đơn `()` chỉ là biểu thức tham chiếu tới đối tượng phương thức (*bound method object*) chứ không thực thi phương thức đó. Vì đây vẫn là một biểu thức hợp lệ trong Python nên trình thông dịch không báo lỗi cú pháp hay runtime.
- **Cách sửa:** Thêm dấu ngoặc đơn để gọi hàm:
  ```python
  self._cache.clear()
  ```

## 6. Số lần gọi dịch vụ và thời gian tiết kiệm được sau khi sửa
Trong kịch bản kiểm tra có tổng cộng: `4` lần hỏi ban đầu + `1.000` lần hỏi `Car 5.2 km` + `1` lần hỏi giờ cao điểm = **`1.005` lần hỏi giá**.
- **Sau khi sửa (có bộ nhớ đệm):** Dịch vụ chỉ bị gọi **`4` lần** (`3` lần ở giờ thường cho các khóa `(5.2, "Bike")`, `(5.2, "Car")`, `(5.8, "Bike")`, và `1` lần sau khi `reset()` ở giờ cao điểm cho `(5.2, "Car")`).
- **Nếu không có bộ nhớ đệm:** Dịch vụ phải bị gọi **`1.005` lần**.
- **Số lần gọi tiết kiệm được:** `1.005 - 4 = 1.001` lần.
- **Thời gian tiết kiệm được (với 300 ms / lần gọi):** `1.001 × 300 ms = 300.300 ms = 300,3 giây` (~ `5 phút`).

## 7. Năm bộ dữ liệu thử nghiệm

| STT | Kịch bản kiểm thử | Đầu vào | Kết quả mong đợi |
|---|---|---|---|
| 1 | Cùng quãng đường, hai loại xe | `quote(5.2, "Bike")`, `quote(5.2, "Car")` | `Bike = 35400`, `Car = 90700`, `calls = 2`, `size = 2` |
| 2 | Hai quãng đường làm tròn về cùng `0.1 km` | `quote(5.2, "Bike")`, `quote(5.24, "Bike")` | Cả hai trả về `35400`, `calls = 1`, `size = 1` |
| 3 | Hỏi lại sau khi `reset()` | `quote(5.2, "Car")` → `surge = 1.5` → `reset()` → `quote(5.2, "Car")` | Trước reset: `90700`; sau `reset()`: `size = 0`; hỏi lại: `136100`, `calls = 2`, `size = 1` |
| 4 | Giờ cao điểm đổi mà **không** `reset()` | `quote(5.2, "Car")` → `surge = 1.5` (không gọi `reset()`) → `quote(5.2, "Car")` | Vẫn trả giá cũ trong cache là `90700` (*stale cache*), `calls = 1`, `size = 1` |
| 5 | 1.000 lần hỏi cùng khóa | Gọi `quote(5.2, "Car")` 1.000 lần liên tiếp | Mọi lần đều trả về `90700`, `calls = 1`, `size = 1` |

## 8. Bộ nhớ đệm có lớn mãi không? Ước lượng số khóa tối đa và khi nào không đáng dùng
- **Bộ nhớ đệm có lớn mãi không?** Với phạm vi quãng đường cố định và hữu hạn, số khóa trong `self._cache` là **hữu hạn** (chưa kể sẽ bị xóa mỗi khi `reset()` khi đổi hệ số `surge`).
- **Ước lượng số khóa tối đa (từ `0.1` đến `50.0 km`, bước `0.1 km`, `2` loại xe):**
  - Số mức quãng đường: `50.0 / 0.1 = 500` mức.
  - Số loại xe: `2` (`Bike`, `Car`).
  - Tổng số khóa tối đa: `500 × 2 = 1.000` khóa (rất nhỏ, chỉ tốn vài chục KB bộ nhớ).
- **Khi nào bộ nhớ đệm không đáng dùng?**
  - Khi dữ liệu **biến động liên tục** (ví dụ hệ số `surge` đổi từng giây), khiến phải `reset()` liên tục và tỷ lệ cache hit rất thấp.
  - Khi **không có sự lặp lại** truy vấn (mỗi khách đi một quãng đường/thông số hoàn toàn khác nhau).
  - Khi chi phí tính toán hoặc gọi dịch vụ vốn đã cực nhanh và rẻ, không đáng để đánh đổi độ phức tạp quản lý tính nhất quán dữ liệu (stale cache).
