@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Hay cai moi truong .venv theo README.md truoc khi chay.
  pause
  exit /b 1
)
rem Windows may allow two Streamlit servers to share one port.
".venv\Scripts\python.exe" -c "import socket,sys; s=socket.socket(); s.settimeout(1); sys.exit(2 if s.connect_ex(('127.0.0.1',8501))==0 else 0)"
if errorlevel 2 (
  echo Cong 8501 dang duoc su dung. Khong khoi dong them may chu.
  echo Neu IO dang chay, hay mo http://127.0.0.1:8501
  echo Sau khi cap nhat ma nguon, nhan Ctrl+C trong cua so IO cu roi chay lai Chay_IO.bat.
  pause
  exit /b 0
)
if errorlevel 1 (
  echo Khong kiem tra duoc cong 8501.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -X utf8 -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
if errorlevel 1 pause
