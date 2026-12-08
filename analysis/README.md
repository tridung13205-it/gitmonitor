# Phân tích đồ thị NetworkX

Thư mục này chứa code tính toán đồ thị đồng sửa tệp và chỉ số mạng (Degree Centrality, Betweenness Centrality).

## Cấu trúc
```
analysis/
  requirements.txt          # Dependencies Python
  .env.example              # Mẫu biến môi trường
  config.py                 # Cấu hình từ biến môi trường
  graph_builder.py          # Xây dựng dữ liệu đồng sửa từ commit
  metrics.py                # Tính toán NetworkX (đồ thị, chỉ số trung tâm)
  weekly_analysis.py        # Orchestrator: chạy phân tích tuần, lưu vào DB
```

## Cách chạy
```bash
cd D:\DienToanDamMay\project\analysis
pip install -r requirements.txt
copy .env.example .env
# Chỉnh .env với DATABASE_URL

# Ví dụ chạy phân tích tuần cho repository ID = 1
python -c "
import asyncio
from analysis.weekly_analysis import run_weekly_analysis
from datetime import datetime

result = asyncio.run(run_weekly_analysis(repository_id=1, reference_date=datetime.now()))
print(result)
"
```

## Quy tắc xây dựng đồ thị
- Node = thành viên nhóm (kể cả thành viên không có cạnh).
- Cạnh = hai thành viên sửa cùng ≥1 tệp trong tuần, cách nhau ≤7 ngày, cùng tuần.
- Trọng số cạnh = số tệp khác nhau.
- Tính Degree Centrality, Betweenness Centrality trên đồ thị vô hướng không trọng số.
