# 酒店房态协同 Agent 的五个 Skill

一张核对单包含当时的房态、所用资料的版本、未解决事项和下一步建议。前台要知道“为什么还要查”，接手人要知道“具体做什么”。两人看到的待办来自同一张核对单。

## 调用路径

`POST /api/checks` 接收业务编号与房态版本。服务端从会话确定酒店和岗位。[run_check](../app/harness.py) 先查本店证据，再判定房态，最后生成解释和清单。计算结束后在事务中复核版本和时效，核对有效才保存结果。

| Skill | 传入 | 返回 | 谁调用、何时停止 |
| --- | --- | --- | --- |
| [retrieve](../app/harness.py) | 数据库连接、酒店、问题、可选业务单号 | 含 ID、版本、原文和来源的证据列表 | 房态协同 Agent 与问答。先按酒店过滤，再结合词项和图谱排序，最多取 4 条 |
| [assess_room](../app/skills.py) | 快照字典、可选 Unix 核对时点 | `status`、`codes`、`reasons`、`needs_human` | 房态协同 Agent、列表和公开样例。缺失可以同时命中多条，记录齐全也保留人工决定 |
| [generate](../app/harness.py) | 认证用户、提问、证据、可选事实 | `explanation`、`citations`、`mode`、`reason` | 房态协同 Agent、问答及 Wiki 整理。无依据时不请求模型，模型超时或引用不合格时返回规则说明，Wiki 只接受真实推理结果 |
| [build_handoff](../app/skills.py) | 同一房间的快照和本轮判定 | 房号、版本、`tasks` 与 `notice` | 房态协同 Agent 与样例导出。按风险码逐项生成，模型的自由文本不改变待办 |
| [review_is_current](../app/skills.py) | 当前快照、核对单、规则 ID 到版本的映射、可选时点 | 真或假 | 房态协同 Agent 保存前、分派前、接手前。单号、版本、采集时间、所引规则或当前风险有变时返回假，接口拒绝使用旧单 |

## 不启动服务也能跑的例子

安装项目依赖后，从 `hotel-room-status` 目录在 Python 环境执行。下面固定核对时刻，对比一间房在第 12 小时和再过 1 秒后的差异。

```python
from app.skills import assess_room, build_handoff, review_is_current

room = dict(id="A-101", room="101", version=1, updated=1800000000,
            cleaning="DONE", inspection="PENDING", repair="NOT_APPLICABLE")
deadline = room["updated"] + 12 * 3600
assessment = assess_room(room, now=deadline)
assert assessment["codes"] == ["INSPECTION"]
print(build_handoff(room, assessment)["tasks"])

run = dict(case_id=room["id"], case_version=1, as_of=room["updated"],
           evidence=[{"id": "a-check", "version": 1}], **assessment)
assert review_is_current(room, run, {"a-check": 1}, now=deadline)
assert not review_is_current(room, run, {"a-check": 1}, now=deadline + 1)
print(assess_room(room, now=deadline + 1)["codes"])
```

先得到“请客房人员查房并登记结果”。再过一秒，风险列表变为 `["INSPECTION", "EXPIRED"]`。即使房号和版本都没有变，前台也要重新核对，明确安排获取最新记录。

## 谁能完成交接

- 前台或管理员阅读依据、选择本店有效客房人员并主动确认，才可调用 [POST /api/handoffs](../app/main.py)。同一核对单重复提交返回已有任务。
- 只有指定人员可以在 `POST /api/handoffs/{task_id}/accept` 确认接手。版本冲突返回 409，原记录保留。接手不会改变查房状态或办理入住。
- 公开演练的角色切换与版本更新只用于展示上述流程。后台权限和事务由[接口测试](../tests/test_mvp.py)验证，纯规则见[边界用例](../tests/test_room_skills.py)，真实模型与服务见[验证脚本](../scripts/verify.py)。
