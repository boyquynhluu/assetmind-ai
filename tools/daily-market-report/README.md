# Daily Market Report — AssetMind AI

Công cụ Python lấy dữ liệu thị trường, tính chỉ báo kỹ thuật, (tuỳ chọn) xin Claude viết nhận định,
rồi gửi bản tin lên Telegram mỗi sáng bằng GitHub Actions.

## Kiến trúc

```
providers/  (I/O)          analysis/ (thuần, có test)        output
┌──────────────────┐      ┌───────────────────────────┐      ┌───────────────┐
│ yahoo.py  OHLC   │ ───▶ │ indicators.py SMA/RSI/Vol │ ───▶ │ report.py HTML│ ─▶ telegram.py
│ fx.py   USD/VND  │      │ signals.py   điểm -5..+5  │      │ ai_commentary │    (chia ≤4000 ký tự)
└──────────────────┘      └───────────────────────────┘      └───────────────┘
```

- **Nguồn dữ liệu** (miễn phí, không cần key): Yahoo Finance chart API; tỷ giá dự phòng open.er-api.com.
- **Vàng, bạc**: giá thế giới (GC=F, SI=F) và giá quy đổi VND/lượng.
- **Bất động sản**: theo dõi qua 8 cổ phiếu ngành (VHM, VIC, VRE, NVL, KDH, NLG, DXG, PDR), vì không có API
  giá nhà đất công khai. Đây là chỉ báo tâm lý thị trường, không phải giá nhà đất. Sửa danh mục trong `config.py`.
- **Chỉ báo**: % thay đổi 1 ngày / 1 tuần / 1 tháng, SMA20/50/200, RSI14 (Wilder), biến động 30 phiên (năm hoá),
  max drawdown, vị trí trong biên 52 tuần.
- **Chấm điểm xu hướng** -5..+5 bằng quy tắc minh bạch (giá so với SMA, SMA20 so với SMA50, động lượng 1 tháng).
- **Quy đổi VND/lượng** = USD/oz × 37,5/31,1035 × USD/VND (chưa gồm thuế, phí và chênh lệch giá SJC).
- **Nhận định AI**: chỉ chạy khi có `ANTHROPIC_API_KEY`; lỗi AI không chặn việc gửi bản tin.
- **Chịu lỗi**: một tài sản lỗi chỉ bị liệt kê ở cuối bản tin. Job chỉ fail khi không lấy được tài sản nào
  hoặc gửi Telegram thất bại.

## Cài đặt GitHub Actions

1. Tạo bot: chat với **@BotFather** → `/newbot` → lấy **token**.
2. Lấy **chat id**: nhắn tin cho bot (hoặc thêm bot vào group/channel làm admin), rồi mở
   `https://api.telegram.org/bot<TOKEN>/getUpdates` và tìm `chat.id` (channel có dạng `-100…`).
3. Repo → **Settings → Secrets and variables → Actions**:

   | Loại | Tên | Bắt buộc | Ghi chú |
   |---|---|---|---|
   | Secret | `TELEGRAM_BOT_TOKEN` | ✅ | |
   | Secret | `TELEGRAM_CHAT_ID` | ✅ | Nhiều chat: `id1,id2` |
   | Secret | `ANTHROPIC_API_KEY` | ❌ | Bật nhận định AI |
   | Variable | `AI_MODEL` | ❌ | Mặc định `claude-opus-5-5` |

4. Workflow [`.github/workflows/daily-market-report.yml`](../../.github/workflows/daily-market-report.yml)
   chạy **07:30 sáng giờ VN, thứ 2 đến thứ 7**. Chạy tay: tab **Actions → Daily Market Report → Run workflow**
   (có tuỳ chọn `dry_run`, `no_ai`, `test_telegram`). **Lần đầu nên chạy với `test_telegram`** để xác nhận
   token và chat id trước khi chờ lịch chạy. File JSON phân tích được lưu thành artifact 30 ngày.

> Lưu ý: GitHub tự tắt lịch chạy (schedule) nếu repo public không có hoạt động trong 60 ngày.
> Cron của GitHub cũng có thể trễ vài phút khi hệ thống tải cao.

## Chạy local

```bash
cd tools/daily-market-report
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pytest -q

python -m assetmind_report --dry-run                 # in ra màn hình, không gửi
python -m assetmind_report --dry-run --output out/r.json
cp .env.example .env   # điền token; tool tự đọc .env, không cần export
python -m assetmind_report --test-telegram           # kiểm tra token + gửi 1 tin thử
python -m assetmind_report                           # gửi thật
```

## Mở rộng

- Thêm/bớt cổ phiếu BĐS: sửa `REAL_ESTATE_STOCKS` trong `config.py` (mã Yahoo dạng `XXX.VN`).
- Thêm nguồn dữ liệu (giá SJC, bất động sản…): thêm module vào `providers/`, trả về `PriceSeries` hoặc
  một dataclass riêng, rồi gọi trong `main.py`. API công khai của SJC hiện bị Cloudflare chặn với client tự động,
  nên chưa được tích hợp.
- Có thể tái dùng `analysis/` trong skill `gold-price-analysis` / `market-trend-analysis` của AssetMind.

⚠️ Bản tin chỉ để tham khảo, không phải khuyến nghị đầu tư.
