"""使用制度查找工具回答三问，并对比移除工具后的表现。"""
import os

from langchain.agents import create_agent
from langchain.tools import tool
from langchain_ollama import ChatOllama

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


@tool
def search_policy(keyword: str) -> str:
    """按制度分类关键词检索单行原文。未找到时返回未提及。"""
    aliases = {"金额审核": "审批", "审核": "审批", "审批人": "审批", "住宿标准": "住宿"}
    search_term = aliases.get(keyword.strip(), keyword.strip())
    matches = [line for line in POLICY.splitlines() if search_term and search_term in line]
    return "\n".join(matches) or "文档未提及"


def main() -> None:
    """运行真实的 Ollama 模型，打印实际调用的工具与回答。"""
    no_tool = os.getenv("LAB_NO_TOOL") == "1"
    agent = create_agent(
        model=ChatOllama(model="qwen3:8b", base_url=MODEL_BASE, temperature=0, reasoning=False),
        # 对照实验仅移除工具，问题、模型和系统提示保持一致。
        tools=[] if no_tool else [search_policy],
        system_prompt=(
            "回答青禾科技报销问题。可用时先用 search_policy，"
            "住宿查住宿，金额审核查审批，礼品查礼品。"
            "只凭工具返回的制度原文答复。数字和审批人需引用原文。"
            "缺少制度依据则回答：文档未提及，建议咨询财务部。"
        ),
    )
    print("模型：qwen3:8b | 模式：" + ("删工具" if no_tool else "正常"))
    for question in QUESTIONS:
        result = agent.invoke(
            {"messages": [{"role": "user", "content": question}]},
            config={"recursion_limit": 12},
        )
        calls = [call for msg in result["messages"] for call in getattr(msg, "tool_calls", [])]
        print("问：", question)
        print("工具：", [call["args"] for call in calls])
        print("答：", result["messages"][-1].content)


if __name__ == "__main__":
    main()
