# Phần mở rộng (Stretch) · Lab Day 28 (`t4d28`)

- **MSHV:** 2A202603355
- Mã nguồn: `stretch/cluster_bootstrap.py` (ST1), `stretch/cem_hunter.py` (ST2)
- Kết quả: `stretch/out/st1_cluster_bootstrap.json`, `stretch/out/st2_cem_hunter.json`
- Tái tạo:
  ```bash
  python stretch/cluster_bootstrap.py      # n_boot = 2000, seed = 13
  python stretch/cem_hunter.py             # ngân sách 120 lượt/seed, 20 seed
  ```

## ST1 · Scene-Cluster Bootstrap so với Episode Bootstrap

**Thiết lập.** Chạy lại 60 kịch bản ghép cặp trên dữ liệu MSHV, chia thành 15 cụm cảnh × 4 lượt (`cluster_id`). Với mỗi phiên bản, so sánh 3 khoảng tin cậy 95 %:

- **Wilson:** công thức nhị thức, giả định các lượt độc lập.
- **Episode bootstrap:** lấy mẫu lại có hoàn lại từng lượt, giả định các lượt độc lập.
- **Scene-cluster bootstrap:** lấy mẫu lại có hoàn lại cả cụm, dùng hàm `scene_cluster_bootstrap_ci` của CP4.

Để đo mức tương quan trong cụm, tính thêm ICC(1) bằng ANOVA một chiều và hệ số thiết kế `deff = 1 + (m − 1)·ICC`, với `m = 4`.

| Phiên bản | Đạt | Wilson 95 % | Episode BS | Cluster BS | Rộng ep | Rộng cl | cl/ep | ICC | deff |
|---|---|---|---|---|---|---|---|---|---|
| `v1` (SafeRule + det-v1) | 51/60 | [0.739, 0.919] | [0.750, 0.933] | [0.733, 0.950] | 0.183 | 0.217 | **1.18** | +0.282 | 1.85 |
| `v2_monolith` (PercMLP + det-v2) | 6/60 | [0.047, 0.201] | [0.033, 0.183] | [0.033, 0.183] | 0.150 | 0.150 | 1.00 | +0.030 | 1.09 |
| `v2_patched` (PercMLP_plus + det-v2 vá) | 59/60 | [0.911, 0.997] | [0.950, 1.000] | [0.950, 1.000] | 0.050 | 0.050 | 1.00 | 0.000 | 1.00 |
| Đối chứng: cả cụm cùng đạt/trượt | 40/60 | [0.541, 0.773] | [0.550, 0.783] | [0.400, 0.867] | 0.233 | 0.467 | **2.00** | +1.000 | 4.00 |

**Nhận xét.**

1. **Khoảng theo cụm chỉ rộng ra khi các lượt trong cụm tương quan nhau.**
   - Ở ca đối chứng, ICC = 1: mỗi cụm thực chất chỉ là 1 mẫu, nên 60 lượt chỉ tương đương 15 mẫu độc lập. Khoảng theo cụm rộng **gấp 2 lần** (√4 = √deff), từ ±0,12 thành ±0,23. Nếu dùng Wilson hay episode bootstrap, ta sẽ tự tin quá mức gần gấp đôi.
   - Với `v1`, ICC ≈ 0,28 và deff ≈ 1,85, nên khoảng theo cụm rộng hơn khoảng 18 %. Cận dưới giảm từ 0,750 xuống 0,733. Với ngưỡng R4 là 0,80, kết luận về `v1` không đổi, nhưng một ứng viên sát ngưỡng có thể đổi từ ĐẠT sang TRƯỢT.
   - Với `v2_monolith` và `v2_patched`, ICC ≈ 0, nên hai kiểu bootstrap cho cùng một khoảng.
2. **ICC trên dữ liệu này nên đọc thận trọng.** Trong `data/generate.py`, 4 lượt của một cụm được sinh **độc lập**; `cluster_id` chỉ là nhãn gán sau. ICC = 0,28 của `v1` vì vậy nhiều khả năng do ngẫu nhiên khi chỉ có 15 cụm, không phải tương quan cảnh thật. Bài học rút ra là cách làm, không phải con số: dữ liệu log thật (nhiều cửa sổ cắt từ cùng một đoạn phố) sẽ giống ca đối chứng hơn, và khi đó bắt buộc phải bootstrap theo cụm.
3. **Bootstrap suy biến ở tỷ lệ gần 100 %.** Với `v2_patched` (59/60), cả hai kiểu bootstrap cho cận dưới 0,950, cao hơn Wilson (0,911). Lý do: một mẫu bootstrap gần như không thể chứa nhiều hơn 1 lượt trượt. Trường hợp này Wilson trung thực hơn, đúng với lý do cổng R4 dùng cận dưới Wilson. Với tỷ lệ cực đoan, nên báo cáo cả hai khoảng, hoặc lấy giá trị bảo thủ hơn, ví dụ `min(Wilson_low, Cluster_low)`.

## ST2 · Săn biên va chạm của `PercMLP_plus` bằng CEM

**Thiết lập.**

- **Không gian tìm kiếm:** `v_init ∈ [1.4, 2.0]` m/s, `gap_cut ∈ [1.0, 3.5]` m, `extra_delay_s ∈ [0, 0.8]` s. Dải trễ được mở rộng theo gợi ý trong `docs/STRETCH.md`.
- **Kịch bản cắt ngang chuẩn:** `t_cut = 2.0` s, `v_lead = 0.05` m/s.
- **Định nghĩa lỗi:** va chạm, hoặc `min_ttc < 0,4 s`.
- **Ngân sách:** 120 lượt gọi `run_episode` cho mỗi seed, chạy 20 seed.
- **CEM:**
  - Mỗi vòng lấy 20 mẫu Gauss, cắt về trong biên.
  - Elite là 25 % mẫu nguy hiểm nhất (`min_ttc` nhỏ nhất, va chạm tính `min_ttc = 0`), chọn trên toàn bộ lịch sử.
  - Cập nhật mean/std với hệ số làm trơn 0,7, và giữ độ lệch chuẩn tối thiểu bằng 4 % độ rộng miền.
- **Đối chứng:** Monte Carlo (MC) lấy mẫu đều trên cùng miền và cùng ngân sách.

| Phương pháp | Lỗi TB / 120 lượt | Va chạm TB | Ô lỗi khác nhau TB (lưới 5×5×5) | Seed có lỗi | Trung vị lượt tới lỗi đầu |
|---|---|---|---|---|---|
| Monte Carlo đều | 39,5 | 23,9 | 26,4 | 20/20 | 2 |
| **CEM** | **94,5** | **79,7** | **31,1** | 20/20 | 1 |

- **Tỷ lệ phát hiện lỗi trên mỗi lượt gọi:** MC = 0,329, CEM = 0,787. CEM hiệu quả hơn **2,4 lần** về số lỗi, và hơn **3,3 lần** nếu chỉ đếm va chạm (79,7 so với 23,9).
- **Ca nguy hiểm nhất (CEM, seed 0):** `v_init = 1,60`, `gap_cut = 1,64`, `extra_delay = 0,80 s`, dẫn tới va chạm.

**Ảnh hưởng của trục độ trễ.** Phần quét này nằm ngoài ngân sách: cố định `v_init = 1,60`, `gap_cut = 1,94` (lùi 0,3 m khỏi ca va chạm), rồi quét độ trễ.

| extra_delay (s) | 0,0 | 0,1 | 0,2 | 0,3 | 0,4 | 0,6 | 0,8 |
|---|---|---|---|---|---|---|---|
| `min_ttc` (s) | 1,059 | 0,948 | 0,830 | 0,705 | 0,569 | **0,199** | **0 (va chạm)** |

**Nhận xét trung thực.**

1. **CEM tốt hơn, nhưng chỉ khoảng 2,4 lần, chưa tới mức 5 lần mà rubric gợi ý.** Lý do là miền tìm kiếm có `gap_cut` xuống tới 1,0 m và trễ tới 0,8 s, nên lỗi ở đây **không hiếm**: MC đã có 33 % mẫu lỗi và chỉ cần trung vị 2 lượt là gặp lỗi đầu tiên. Lợi thế của CEM sẽ lớn hơn nhiều khi vùng lỗi thật sự hiếm, ví dụ khi thu hẹp miền về dải vận hành thường ngày `gap_cut ≥ 1,8` m và trễ `≤ 0,2` s.
2. **CEM khai thác sâu nhưng không phủ rộng hơn bao nhiêu.** Số ô lỗi khác nhau chỉ tăng từ 26,4 lên 31,1, tức gấp 1,2 lần. CEM dồn mẫu vào một vùng nguy hiểm, có ích để ước lượng chính xác biên va chạm ở vùng đó. Muốn tìm được *nhiều kiểu* lỗi khác nhau thì cần thêm cơ chế đa dạng hoá, ví dụ CEM nhiều mode hoặc phạt các mẫu trùng ô.
3. **Ở dải trễ ≤ 0,2 s, trục trễ gần như không đổi kết luận.** Ở mức này `min_ttc` chỉ giảm từ 1,06 xuống 0,83 s và vẫn trên ngưỡng 0,4 s. Kết quả này khớp với đường cong `latency_stress_curve` phẳng và với nhận xét rằng R6 là cổng dự phòng (BENCHMARK.md). Trễ chỉ đẩy hệ thống qua biên từ khoảng **0,5–0,6 s trở lên**: `min_ttc` bằng 0,199 s ở 0,6 s và va chạm ở 0,8 s. Vì vậy, độ trễ truyền lệnh chỉ đáng lo khi trễ toàn chuỗi tăng lên mức nửa giây, chẳng hạn khi mạng bị nghẽn hoặc khi chạy suy luận trên thiết bị yếu. Ở mức +200 ms mà cổng kiểm tra, nút thắt thật vẫn là trễ nhận diện và việc bỏ sót vật cản, đúng như Oracle Substitution ở CP4 đã chỉ ra.
