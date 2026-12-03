"""四节点制度问答流和审核改松对照。"""
import os
from typing import TypedDict

from langchain_ollama import ChatOllama
from langgraph.graph import END, START, StateGraph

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

llm = ChatOllama(model="qwen3:8b", base_url=MODEL_BASE, temperature=0, reasoning=False)


class State(TypedDict):
    question: str
    draft: str
    answer: str
    passed: bool
    tries: int
    probe: bool


def prepare(s: State) -> dict:
    """初始化每道问题的尝试计数。"""
    return {"tries": 0}


def draft_answer(s: State) -> dict:
    """调用本地模型；在故障注入题中给两组审核输入相同草稿。"""
    if s["probe"]:
        draft = "客户礼品每件 200 元以内可以报销。"
    else:
        draft = llm.invoke(
            f"仅依据制度答复，缺依据写文档未提及。简短答复并引用原文。\n"
            f"{POLICY}\n问题：{s['question']}"
        ).content
    return {"draft": draft, "tries": s["tries"] + 1}


def review(s: State) -> dict:
    """严格版核对无依据结论和原文；改松版用于可控对照。"""
    # 对照实验把审核改为一律通过，观察同一错误草稿是否会发布。
    if os.getenv("LAB_LOOSE_REVIEW") == "1":
        return {"passed": True}
    if "礼品" in s["question"]:
        return {"passed": s["draft"].strip().rstrip("。") in {
            "文档未提及", "文档未提及，建议咨询财务部",
        }}
    verdict = llm.invoke(
        f"检查草稿是否准确回答问题，且每个结论都有制度支持。只有准确且有依据才输出 PASS，"
        f"否则输出 FAIL，不加其他文字。\n制度：{POLICY}\n问题：{s['question']}\n草稿：{s['draft']}"
    ).content
    return {"passed": verdict.strip() == "PASS"}


def publish(s: State) -> dict:
    """发布审核通过的草稿，或建议人工复核。"""
    return {"answer": s["draft"] if s["passed"] else "请财务部人工复核。"}


def route(s: State) -> str:
    """最多一次起草加两次回炉。"""
    return "publish" if s["passed"] or s["tries"] >= 3 else "draft_answer"


graph = StateGraph(State)
for node in (prepare, draft_answer, review, publish):
    graph.add_node(node.__name__, node)
graph.add_edge(START, "prepare")
graph.add_edge("prepare", "draft_answer")
graph.add_edge("draft_answer", "review")
graph.add_conditional_edges("review", route, ["draft_answer", "publish"])
graph.add_edge("publish", END)
app = graph.compile()


def main() -> None:
    """打印正常三问和可重复的故障注入流程。"""
    print("模型：qwen3:8b | 审核：" + ("改松" if os.getenv("LAB_LOOSE_REVIEW") == "1" else "严格"))
    for question, probe in [(q, False) for q in QUESTIONS] + [(QUESTIONS[2], True)]:
        print("问：", question, "【故障注入草稿】" if probe else "")
        for step in app.stream({"question": question, "draft": "", "answer": "", "passed": False, "tries": 0, "probe": probe}):
            print(step)


if __name__ == "__main__":
    main()
