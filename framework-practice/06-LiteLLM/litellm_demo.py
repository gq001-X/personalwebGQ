"""对照两次实验时仅改变 MODEL，并打印实际 Token 用量。"""
import os

# 用本机模型时无需联网获取价格表。
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")

from litellm import completion

from pathlib import Path

ROOT = Path(__file__).resolve().parent
POLICY_PATH = ROOT / "报销制度说明.txt"
if not POLICY_PATH.exists():
    POLICY_PATH = ROOT.parent / "素材" / "报销制度说明.txt"
POLICY = POLICY_PATH.read_text(encoding="utf-8").split("（说明：本文件")[0].strip()
QUESTIONS = (
    "出差住宿标准是多少？",
    "3000 元的报销谁审批？",
    "给客户买的礼品能报销吗？",
)
MODEL_BASE = "http://127.0.0.1:11434"

# 第一轮使用 ollama_chat/qwen3:8b。第二轮只改下方 MODEL。
MODEL = "ollama_chat/qwen2.5:3b"


def main() -> None:
    """携带相同的原文与提示执行三问，打印计数。"""
    print("模型：", MODEL)
    for question in QUESTIONS:
        result = completion(
            model=MODEL,
            api_base=MODEL_BASE,
            temperature=0,
            timeout=120,
            messages=[
                {
                    "role": "system",
                    "content": "只依据制度回答并引用原文。缺乏专门条款时只回答："
                    "文档未提及，建议咨询财务部。不要再补充允许或禁止的推断。\n" + POLICY,
                },
                {"role": "user", "content": question},
            ],
        )
        print("问：", question)
        print("答：", result.choices[0].message.content)
        print("Token 用量：", result.usage.model_dump(include={"prompt_tokens", "completion_tokens", "total_tokens"}))


if __name__ == "__main__":
    main()
