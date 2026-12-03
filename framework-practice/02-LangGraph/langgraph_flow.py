# 课堂实践示例（简化版）：运行前先在同目录建 .env，写入 DEEPSEEK_API_KEY=你的Key
# 并把第 10 页下载的《报销制度说明.txt》放在同目录（LlamaIndex 那份放 data 文件夹）。
# 代码开头都有 load_dotenv() 读 Key；每份末尾都写了「预期输出」，对得上就是成功。

import os
from dotenv import load_dotenv
load_dotenv()

from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langchain_deepseek import ChatDeepSeek

llm = ChatDeepSeek(model="deepseek-chat")
DOC = open("报销制度说明.txt", encoding="utf-8").read()

class State(TypedDict):
    question: str
    draft: str
    passed: bool
    tries: int

def draft_answer(s: State):
    prompt = ("只能依据下面制度回答，制度里没有的就写「文档未提及」。\n制度：\n"
              + DOC + "\n问题：" + s["question"])
    return {"draft": llm.invoke(prompt).content, "tries": s["tries"] + 1}

def review(s: State):
    prompt = ("审核下面回答有没有编造制度里没有的信息，只回答 PASS 或 FAIL。\n制度：\n"
              + DOC + "\n回答：" + s["draft"])
    # 对照：审核改松时直接通过，保留同一草稿观察差异。
    if os.getenv("LAB_LOOSE_REVIEW") == "1":
        return {"passed": True}
    return {"passed": llm.invoke(prompt).content.strip() == "PASS"}

def prepare(s: State):
    """初始化尝试次数。"""
    return {"tries": 0}

def publish(s: State):
    """发布通过审核的草稿；超过重试上限时建议人工复核。"""
    return {"draft": s["draft"] if s["passed"] else "请财务部人工复核。"}

def route(s: State):
    """首次起草后最多回炉两次。"""
    return "publish" if s["passed"] or s["tries"] >= 3 else "draft_answer"

g = StateGraph(State)
for node in [prepare, draft_answer, review, publish]:
    g.add_node(node.__name__, node)
g.add_edge(START, "prepare")
g.add_edge("prepare", "draft_answer")
g.add_edge("draft_answer", "review")
g.add_conditional_edges("review", route, ["draft_answer", "publish"])
g.add_edge("publish", END)
app = g.compile()

if __name__ == "__main__":
    for question in ["出差住宿标准是多少？", "3000 元的报销谁审批？", "给客户买的礼品能报销吗？"]:
        print("问：", question)
        for step in app.stream({"question": question, "draft": "", "passed": False, "tries": 0}):
            print(step)
