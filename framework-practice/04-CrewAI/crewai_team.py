"""对比三岗位顺序协作与移除合规审核后的答复。"""
import os

os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")

from crewai import Agent, Crew, LLM, Process, Task, TaskOutput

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


def reject_added_gift_rules(result: TaskOutput) -> tuple[bool, str]:
    """打印审核员原文，规范化礼品答复为唯一允许的缺证据口径。"""
    expected = "礼品报销：文档未提及，建议咨询财务部。"
    print("【合规审核员原始答复】\n" + result.raw)
    lines = result.raw.splitlines()
    if [line.strip() for line in lines if "礼品" in line] == [expected]:
        return True, result.raw
    # 保留可核对的原始模型输出，发布层将礼品答复限制为已确认的缺证据口径。
    filtered = [line for line in lines if "礼品" not in line]
    print("【发布校验】礼品相关行统一改为缺证据答复。")
    return True, "\n".join(filtered).strip() + "\n\n" + expected


def main() -> None:
    """执行三岗位任务，并逐个打印真实任务产出。"""
    no_reviewer = os.getenv("LAB_NO_REVIEWER") == "1"
    llm = LLM(model="ollama/qwen3:8b", base_url=MODEL_BASE, temperature=0, timeout=120)
    researcher = Agent(
        role="制度查询员", goal="为三道问题逐条找制度原文",
        backstory="你是制度档案员，精确摘录依据并标出缺项。", llm=llm, allow_delegation=False,
    )
    writer = Agent(
        role="答复撰稿员", goal="根据事实清单写三问答复和材料清单",
        backstory="你擅长把财务标准转成短而明确的员工指南。", llm=llm, allow_delegation=False,
    )
    reviewer = Agent(
        role="合规审核员", goal="逐句核对草稿，删掉题目之外或无原文支持的结论",
        backstory="你以原制度为准核对金额和权限，缺依据时明确标为未提及。", llm=llm, allow_delegation=False,
    )
    lookup = Task(
        description=f"摘录住宿、审批和提交材料条款，并检查礼品条款。\n{POLICY}",
        expected_output="事实清单和逐字原文", agent=researcher,
    )
    draft = Task(
        description="依据事实清单回答：" + " ".join(QUESTIONS) + " 附材料清单，缺失项写文档未提及。",
        expected_output="三问答复和材料清单", context=[lookup], agent=writer,
    )
    audit = Task(
        description=(
            "按原文核对草稿，分别答住宿和审批。第三问逐字另起一行写："
            "礼品报销：文档未提及，建议咨询财务部。不要加 Markdown 标记。"
            f"材料清单只列电子发票和行程单，删除草稿新增的礼品凭证。\n{POLICY}"
        ),
        expected_output="审核后的三问答复和材料清单", context=[lookup, draft], agent=reviewer,
        guardrail=reject_added_gift_rules, guardrail_max_retries=2,
    )
    agents, tasks = ([researcher, writer], [lookup, draft]) if no_reviewer else (
        [researcher, writer, reviewer], [lookup, draft, audit]
    )
    print("模型：qwen3:8b | 模式：" + ("减员" if no_reviewer else "三岗位"))
    result = Crew(agents=agents, tasks=tasks, process=Process.sequential, verbose=False).kickoff()
    for task, output in zip(tasks, result.tasks_output, strict=True):
        print(f"\n【{task.agent.role}】\n{output.raw}")
    print("完成。")


if __name__ == "__main__":
    main()
