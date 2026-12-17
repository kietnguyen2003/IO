"""Mỗi phép thử đọc bản dữ liệu mới để không làm thay đổi ví dụ gốc."""
from pathlib import Path
import pytest
from io_model.loaders import load_dataset

ROOT = Path(__file__).resolve().parents[1]

@pytest.fixture
def table():
    return load_dataset(ROOT/"examples/report_3_1_and_3_2.json")

@pytest.fixture
def coeff():
    return load_dataset(ROOT/"examples/report_3_3.json")

@pytest.fixture
def history():
    return load_dataset(ROOT/"examples/vietnam_1989_6sectors.json")
