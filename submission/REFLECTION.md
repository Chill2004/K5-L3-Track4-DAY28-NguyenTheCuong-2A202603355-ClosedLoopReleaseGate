# Phản tư và khai báo sử dụng AI · Lab Day 28 (Buổi 13)

## 1. Khai báo sử dụng công cụ AI

Tôi đã dùng Claude để hỗ trợ viết và sửa mã trong `starter/`. Tôi dùng Codex để gợi ý cho dự đoán, chạy CP0, tổng hợp số liệu từ `results/`, soạn báo cáo và kiểm tra lại phép tính dưới đây.

## 2. Kiểm chứng độc lập

Tôi đối chiếu B3 bằng cách tính trực tiếp từ xác suất không xảy ra va chạm, độc lập với hàm trong `starter/diagnosis.py`. Giả sử 30 lượt độc lập và cùng xác suất va chạm p, xác suất không va chạm lần nào là (1 − p)³⁰. Đặt xác suất này bằng 0,05 để tìm cận trên một phía 95 %.

`p = 1 − 0.05^(1/30) = 0.09503385285530419 ≈ 0.095034`

Kết quả khớp với `zero_crash_30_runs_pmax_95` trong `results/cp4_diagnosis.json`. Vì cận trên vẫn khoảng 9,50 %, quan sát 0/30 chưa đủ để kết luận rủi ro dưới 1 %.