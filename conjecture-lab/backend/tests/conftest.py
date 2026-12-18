import os
import sys
from pathlib import Path

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_conjecture_lab.db")
os.environ["LLM_API_KEY"] = ""  # 테스트는 항상 오프라인 모드
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
