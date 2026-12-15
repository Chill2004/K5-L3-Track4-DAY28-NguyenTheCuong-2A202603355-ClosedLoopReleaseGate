# Báo cáo & Phiếu phát hành v2 · Lab Day 28 (Buổi 13)

- **MSHV:** 2A202603355
- **Họ và tên:** Nguyễn Thế Cường
- **Lớp (L3/L4):** L3

## 1. Dự đoán

Các dự đoán được bổ sung khi thư mục kết quả đã có sẵn, trước khi đọc số liệu CP1–CP5.

| # | Câu hỏi | Dự đoán |
|---|---|---|
| 1 | Bộ nhận thức `det-v2` có độ trễ trung bình ~27 ms (nhỏ hơn ngân sách 33,3 ms ở 30 Hz). Khi phát lại theo thời gian thực trên cảnh đông người, tỷ lệ rớt khung có bằng 0 % không? | Có rớt khung vì một số cảnh đông người có thể mất hơn 33,3 ms. |
| 2 | Planner `EgoMLP` chỉ đọc lịch sử tốc độ 1,5 s qua của chính robot (không nhìn vật cản) sẽ xếp hạng cao hay thấp trên sai số L2 vòng hở? Và chuyện gì xảy ra khi cho tự cầm lái vòng kín? | Hạng cao vòng hở vì tốc độ thường thay đổi ít. Vòng kín dễ đâm vào vật cản vì thiếu tín hiệu để phanh. |
| 3 | Nếu giữ nguyên chuyển động đã ghi của xe bám đuôi trong log (phát lại không phản ứng), planner an toàn phanh sớm trước người đi bộ sẽ gặp hiện tượng gì? | Xe sau tiếp tục chạy theo log và gây va chạm đuôi giả. |
| 4 | Chạy thử 30 lượt đêm mưa không xảy ra va chạm nào (`0/30`): có đủ bằng chứng kết luận xác suất va chạm dưới 1 % ở mức tin cậy 95 % không? | Chưa đủ vì cận trên 95 % vẫn gần 10 %. |
| 5 | Khi huấn luyện bù dữ liệu vòng kín bằng thuật toán DAgger (`PercMLP_plus`), sai số L2 vòng hở so với nhật ký người lái sẽ giảm (tốt hơn) hay tăng (kém hơn) so với `PercMLP`? | ADE sẽ tăng vì DAgger học cả cách phục hồi khi đi lệch quỹ đạo mẫu. |

## 2. Phát lại nhật ký và kiểm toán lát cắt (CP1)

Thẻ `incomplete_manifest` thiếu `model_sha256`. Khi phát lại, không thể xác minh trọng số có khớp bản gốc hay không. Điều này gây khó khăn khi truy nguyên sai khác giữa hai lần chạy.

Độ trễ trung bình của `det-v2` là **26,583548 ms**, nhưng tỷ lệ rớt khung là **0,123333** (12,33 %). Recall trung bình tăng 11,5 điểm phần trăm, trong khi `day_occluded` giảm 6,6 điểm phần trăm (Δ = −0,066), vượt mức giảm cho phép 2 điểm.

## 3. Vòng hở và vòng kín (CP2)

| Planner | Hạng vòng hở | ADE (m) | Hạng vòng kín | Điểm vòng kín |
|---|---:|---:|---:|---:|
| EgoMLP | 1 | 0,032186 | 4 | 0,023879 |
| ConstVel | 2 | 0,261964 | 5 | 0 |
| SafeRule | 3 | 0,405733 | 2 | 0,879 |
| PercMLP_plus | 4 | 0,575243 | 1 | 0,945667 |
| PercMLP | 5 | 0,845973 | 3 | 0,133333 |

**Spearman = −0,6** trên năm planner. Trong [hình CP2](../results/fig_cp2_open_vs_closed.png), EgoMLP đứng đầu theo ADE nhưng va chạm ở 96,67 % lượt vòng kín. Tốc độ gần đây dự báo tốt chuyển động ngắn hạn trong log, nhưng không cho biết khi nào có vật cản. PercMLP có quan sát vật cản, song khi tự lái, mỗi lần phanh thiếu làm khoảng hở tiếp tục thu hẹp. Xe dần đi vào những trạng thái ít gặp trong dữ liệu huấn luyện và tỷ lệ va chạm lên tới 83,33 %.

## 4. Kịch bản và tác nhân phản ứng (CP3)

- Trên 60 lượt, số va chạm đuôi giảm từ 60 khi phát lại cứng xuống 0 khi xe sau phản ứng. Như vậy đã loại **60 va chạm đuôi giả**.
- 90 đoạn log phủ **9/20 ô** khoảng hở × tốc độ (0,45). Còn 11 ô trống.
- Trên [lưới cắt ngang CP3](../results/fig_cp3_cutin_grid.png), PercMLP va chạm ở **30/30 ô (100 %)** và PercMLP_plus ở **0/30 ô (0 %)**.

## 5. Thống kê, chẩn đoán và cổng phát hành (CP4–CP5)

### Tỷ lệ thành công trên 60 kịch bản ghép cặp

| Phiên bản | Thành công | Khoảng Wilson 95 % |
|---|---:|---|
| v1 | 51/60 | [0,738852 – 0,919027] |
| v2_monolith | 6/60 | [0,046642 – 0,201497] |
| v2_staged_patch | 59/60 | [0,911447 – 0,997052] |

Khoảng bootstrap 95 % khi lấy mẫu lại theo cụm cảnh của `v2_staged_patch` là **[0,95 – 1,00]**. Có **10 cặp bất đồng** giữa v1 và bản vá. Trong phép thử riêng có 0/30 va chạm, cận trên một phía 95 % là **0,095034**.

**Oracle Substitution** cho thấy planner là nút thắt lớn nhất. Thay riêng planner làm tỷ lệ thành công tăng 85 điểm phần trăm (+0,85). Loại bỏ độ trễ tăng 6,67 điểm và thay khối nhận thức tăng 0 điểm trên cấu hình này.

**Lá chắn cho PercMLP** dùng `shield_ttc_s = 1.1` s và `shield_brake = 1.6` m/s². Trên 36 kịch bản kiểm tra tách riêng, tỷ lệ va chạm là 0/36 và điểm vòng kín trung bình là 0,95.

### Quyết định theo sáu quy tắc

| Ứng viên | Quyết định | Quy tắc không đạt |
|---|---|---|
| v2_monolith | ROLLBACK | R2 rớt khung, R3 Recall theo lát cắt, R4 cận dưới Wilson, R5 va chạm trên lưới, R6 thành công ở 200 ms |
| v2_dagger_only | HOLD | R2 và R3 |
| v2_staged_patch | PROMOTE | Không có |

[Phiếu phát hành](../results/release_sheet.json) chọn **v2_staged_patch** với hành động **PROMOTE**. Bản vá giảm tỷ lệ rớt khung còn 0,5 % và mức giảm Recall lớn nhất còn 0,5 điểm phần trăm. Cả hai đều nằm trong giới hạn 2 % và 2 điểm phần trăm tương ứng.

### Tỷ lệ thành công theo độ trễ truyền lệnh

| Cấu hình | 0 ms | 100 ms | 200 ms |
|---|---:|---:|---:|
| v1 | 0,85 | 0,85 | 0,85 |
| v2 chưa vá bộ nhận thức (v2_unpatched_det) | 0,95 | 0,95 | 0,95 |
| v2 đã vá | 0,983333 | 0,983333 | 0,983333 |

Cả ba đường đều phẳng. Dòng chưa vá dùng bộ nhận thức cũ của v2 cùng planner đã cải thiện. Riêng v2_monolith chỉ đạt 0 ở 200 ms. Một cách giải thích là khi xe phát hiện vật cản kịp thời, khoảng hở vẫn đủ để phanh sau 200 ms. Nếu nhận diện quá muộn hoặc bỏ sót, ngay cả truyền lệnh tức thì cũng có thể không cứu được tình huống. Các tỷ lệ tổng hợp chưa xác nhận nguyên nhân từng ca. R6 chỉ yêu cầu thành công ít nhất 72 % ở 200 ms, nên chưa thể suy rộng sang độ trễ lớn hơn.

### Bốn lỗi đã sửa

| Lỗi | Tệp trong starter/ | Cách sửa và ảnh hưởng nếu bỏ sót |
|---|---|---|
| B1 | replay.py | Đếm từng khung vượt ngân sách. So trung bình với ngân sách sẽ bỏ qua 12,33 % khung trễ và khiến R2 đạt sai. |
| B2 | open_vs_closed.py | Cho điểm 0 khi va chạm. Chỉ trừ 0,25 vẫn có thể thưởng cho xe đi xa trước khi đâm và làm tăng điểm vòng kín. |
| B3 | diagnosis.py | Dùng cận trên nhị thức khi quan sát 0 lỗi. Trả về 0 sẽ tạo cảm giác chắc chắn sai về rủi ro. |
| B4 | release_gate.py | Tính mức tụt bằng tỷ lệ ở 0 ms trừ tỷ lệ ở 200 ms. Đảo dấu sẽ biến suy giảm thành cải thiện. Đường phẳng ở đây khiến cả hai cách đều cho 0. |

## 6. Đối chiếu dự đoán và lộ trình khắc phục

| Dự đoán | Kết luận từ dữ liệu 2A202603355 |
|---|---|
| 1 | Đúng. Dù trung bình dưới 33,3 ms, vẫn có 12,33 % khung vượt hạn. |
| 2 | Đúng. EgoMLP từ hạng 1 xuống hạng 4 vì lịch sử tốc độ không báo trước nguy cơ. |
| 3 | Đúng. Khi xe trước phanh sớm để nhường người đi bộ, xe sau vẫn bám quỹ đạo cũ và đâm vào xe trước. Chấm theo replay sẽ loại nhầm SafeRule dù cả 60 lần chạy có phản ứng đều tránh được va chạm. |
| 4 | Đúng. Cận trên 9,50 % còn cao hơn mục tiêu 1 %. |
| 5 | Lệch. ADE giảm từ 0,845973 xuống 0,575243 m. Học thêm cách xử lý ca cắt ngang sát có thể giúp xe bám sát cả các đoạn giảm tốc trong log. Cần tách ADE theo tình huống để kiểm tra giải thích này. |

Trong `lib/sim.py`, PercMLP chỉ có thể giảm tốc tối đa 0,68 m/s². Ở cùng vận tốc, phanh yếu cần quãng đường dài hơn nên xe dễ hết khoảng hở khi bị cắt ngang sát. Điều này phù hợp với kết quả va chạm ở cả 30 ô.

Nhiều đoạn log tự nhiên lặp lại cùng dải tốc độ và khoảng hở. Mỗi ô chỉ được tính một lần dù có nhiều mẫu, nên 90 đoạn vẫn chỉ phủ 45 % miền thử. Trên 60 cặp đánh giá, hai bản cùng đạt 50 ca. Trong 10 ca đổi kết quả, chỉ bản vá đạt 9 ca và chỉ v1 đạt 1 ca. Mức tăng ròng là 8/60 (13,33 điểm phần trăm), nhưng cần xem lại ca bản vá làm kém đi.

### Trước lần phát hành tiếp theo

1. Thu thêm cảnh ban ngày bị che khuất và đêm mưa. Dựng mô phỏng cho 11 ô còn trống, ưu tiên khoảng hở nhỏ và tốc độ cao.
2. Chạy bản vá ở chế độ bóng trên cùng luồng cảm biến với v1, giữ quyền điều khiển cho v1. Ghi thời điểm phát hiện, lệnh phanh và khung trễ. Phát lại các ca bất đồng với tác nhân phản ứng rồi đánh giá lại sáu quy tắc trên tập tách riêng.
3. Theo dõi độ trễ ngay từ đầu. Ưu tiên xử lý đường truyền khi thời gian còn lại sau phát hiện và phanh gần bằng độ trễ lệnh, hoặc khi tỷ lệ thành công bắt đầu tụt. Thử thêm các mốc trên 200 ms và độ trễ biến động trước khi mở rộng miền vận hành.