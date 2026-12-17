"""Thuật ngữ hiển thị theo phần Ký hiệu và quy ước và các bảng 1.1, 3.1, 4.1."""
SHEETS = {"Metadata":"Thông tin chung","Sectors":"Danh sách ngành","Z":"Giao dịch trung gian",
          "A":"Hệ số kỹ thuật","Base":"Kỳ cơ sở","FinalDemand":"Nhu cầu theo mục đích",
          "Scenarios":"Kỳ kế hoạch","Capacity":"Công suất"}
FIELDS = {"key":"Thông tin","value":"Giá trị","sector_id":"Mã ngành","sector_name":"Tên ngành",
          "X0":"Sản lượng kỳ cơ sở","B0":"Nhu cầu cuối cùng kỳ cơ sở",
          "B1":"Nhu cầu cuối cùng kỳ kế hoạch","imports":"Nhập khẩu","wages":"Tiền lương",
          "depreciation":"Khấu hao","taxes":"Thuế","profits":"Lợi nhuận","value_added":"Giá trị tăng thêm",
          "mu":"Hệ số nhập khẩu","g":"Tỷ trọng giá trị tăng thêm","consumption":"Tiêu dùng",
          "investment":"Tích lũy","exports":"Xuất khẩu","capacity":"Công suất",
          "scenario_id":"Mã phương án","scenario_name":"Tên phương án"}
META = {"mode":"Dạng số liệu","dataset_id":"Tên bộ số liệu","unit":"Đơn vị tiền tệ",
        "period":"Kỳ cơ sở","price_basis":"Cơ sở giá","source":"Nguồn số liệu","description":"Mô tả"}
MODE_LABEL = {"io_table":"Bảng cân đối liên ngành","coefficients":"Ma trận hệ số kỹ thuật"}
KINDS = {"detailed":"I/O chi tiết (5 khoản)",
         "aggregate":"I/O tổng hợp (2 khoản)",
         "coefficients":"Hệ số A và nhu cầu B"}

# Giữ mã gốc khi đọc lại các bộ mẫu trong tài liệu bàn giao.
SAMPLE_META = {
    "dataset_id":{"report_3_1":"Bảng 3.1 và kế hoạch 3.2","report_3_3":"Bài toán hệ số mục 3.3",
                  "vietnam_1989_6sectors":"Việt Nam 1989 (6 ngành)"},
    "period":{"ky_co_so":"cơ sở","bai_toan_he_so":"bài toán hệ số"},
    "unit":{"ty_dong_VND_1989":"tỷ đồng năm 1989",
            "don_vi_gia_tri_tien_te_thong_nhat":"đơn vị giá trị tiền tệ"},
    "price_basis":{"gia_co_dinh_trong_ky_phan_tich":"Giá cố định trong kỳ phân tích",
                   "gia_co_dinh":"Giá cố định","gia_san_xuat_1989":"Giá sản xuất năm 1989"},
    "source":{"Bao cao mau.pdf - Bang 3.1":"Báo cáo mẫu.pdf · Bảng 3.1",
              "Bao cao mau.pdf - muc 3.3":"Báo cáo mẫu.pdf · Mục 3.3",
              "Bao cao mau.pdf - Bang 4.1, so lieu lich su, khong dai dien hien tai":
                  "Báo cáo mẫu.pdf · Bảng 4.1, số liệu lịch sử"}
}

def display_meta(key, value):
    if key=="mode":
        return MODE_LABEL.get(value,value)
    return SAMPLE_META[key].get(value,value) if key in SAMPLE_META else value

HELP = {
    "Z":"Giá trị sản phẩm trong nước mà ngành ở hàng cung cấp cho ngành ở cột để sản xuất.",
    "A":"Giá trị sản phẩm của ngành ở hàng cần dùng trực tiếp để sản xuất một đơn vị giá trị của ngành ở cột.",
    "X0":"Tổng giá trị sản lượng của ngành, gồm phần cung cấp cho sản xuất và nhu cầu cuối cùng.",
    "B0":"Phần sản phẩm trong nước dùng cho tiêu dùng, tích lũy tài sản và xuất khẩu.",
    "imports":"Đầu vào trung gian mua từ nước ngoài. Ghi riêng, không cộng vào giá trị tăng thêm.",
    "wages":"Tiền trả cho người lao động trong kỳ.",
    "depreciation":"Giá trị hao mòn tài sản cố định tính trong kỳ.",
    "taxes":"Khoản thuế trong giá trị tăng thêm theo cách hạch toán của bảng.",
    "profits":"Lợi nhuận của ngành trong kỳ cơ sở.",
    "value_added":"Giá trị ngành tạo ra sau khi trừ đầu vào trung gian trong nước và nhập khẩu.",
    "capacity":"Giới hạn sản lượng trong kỳ kế hoạch, cùng đơn vị tiền tệ với sản lượng.",
    "consumption":"Sản phẩm dùng cho tiêu dùng cuối cùng, chẳng hạn điện sinh hoạt.",
    "investment":"Sản phẩm dùng để tích lũy tài sản, chẳng hạn máy móc mua làm tài sản cố định.",
    "exports":"Giá trị sản phẩm trong nước xuất khẩu.",
    "mu":"Đầu vào nhập khẩu chia cho tổng giá trị sản lượng.",
    "g":"Giá trị tăng thêm chia cho tổng giá trị sản lượng."}

def reverse(mapping: dict, label: str) -> str:
    return next((k for k,v in mapping.items() if v==label),label)
