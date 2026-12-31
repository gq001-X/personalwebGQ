import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.demo import public_demo


# 固定演练时钟，避免同一份公开样例因访问日期不同而改变判定。
SAMPLE_TIME = 1796880597


if __name__ == "__main__":
    target = ROOT / "static" / "public-demo.json"
    # 使用免登录接口的合成样本，跳过数据库和模型。
    data = json.dumps(public_demo(as_of=SAMPLE_TIME), ensure_ascii=False, indent=2)
    target.write_text(data + "\n", encoding="utf-8")
