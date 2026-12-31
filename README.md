# 酒店房态与入住协同 · 郭庆

[打开房态总览](https://gq001-x.github.io/personalwebGQ/hotel-room-status/static/index.html) · [直接演练交接](https://gq001-x.github.io/personalwebGQ/hotel-room-status/static/index.html#handoff) · [项目代码与运行说明](hotel-room-status/) · [教师验收步骤](hotel-room-status/docs/教师验收入口.md)

101 房已清扫，查房记录却还没有补齐。前台怎样知道还差哪一步、应该交给谁、对方有没有接手？工作台分别核对清扫、查房、维修复查和快照时间，生成待办，由前台或管理员确认分派，指定客房人员确认接手。**接手只确认收到了待办，入住由授权人员决定。**

**一分钟体验**　打开交接演练，在 101 房先不勾选就点“确认分派”。读完提示再勾选并分派给客房一组，切换到二组尝试接手。点“模拟房态更新”，检查原任务是否失效。重新核对、分派和接手后可下载本页记录。公开页使用五间合成样例房，刷新浏览器会清空记录，不调用模型。

## 一个 Agent 和五个 Skill

本地前端调用 FastAPI，服务端从 SQLite 读取本店记录。[房态协同 Agent](hotel-room-status/app/harness.py) 的 `run_check` 按固定顺序调用以下能力。Ollama 只负责给出带来源的解释。人员身份、酒店权限、房态结论与状态变更都由服务端校验。

| Skill 与代码 | 输入 | 输出 | 调用方 |
| --- | --- | --- | --- |
| [检索依据 retrieve](hotel-room-status/app/harness.py) | 本店标识、问题、可选业务单号 | 至多 4 条带版本的证据 | 房态协同 Agent、知识问答 |
| [核对房态 assess_room](hotel-room-status/app/skills.py) | 房态快照、核对时点 | 状态、风险码、原因、人工复核标志 | 房态协同 Agent、房态列表、样例导出 |
| [解释依据 generate](hotel-room-status/app/harness.py) | 用户、问题、证据、可选快照 | 说明、引用、实际模式和降级原因 | 房态协同 Agent、问答、Wiki 草稿 |
| [生成待办 build_handoff](hotel-room-status/app/skills.py) | 房号、版本、核对结果 | 分项待办与人工确认提示 | 房态协同 Agent、样例导出 |
| [复核有效性 review_is_current](hotel-room-status/app/skills.py) | 最新快照、原核对单、规则版本、时点 | 是否仍有效，冲突时接口返回 409 | 房态协同 Agent、分派及接手接口 |

[Skill 说明与可运行示例](hotel-room-status/skills/SKILL.md) · [交接接口](hotel-room-status/app/main.py) · [现场调研](hotel-room-status/docs/酒店房态与入住协同-现场调研报告.md) · [业务挖掘](hotel-room-status/docs/酒店房态与入住协同-业务挖掘报告.md) · [技术方案](hotel-room-status/docs/技术方案.md)

## 从仓库根目录复现

在 Windows PowerShell 使用 Python 3.12。首次运行先建环境并安装依赖。已有环境可直接运行第 4 行测试命令。

```powershell
Set-Location hotel-room-status
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe run.py
```

打开 [本机工作台](http://127.0.0.1:8765)，工作人员登录使用首次启动时在本机生成的合成账号。完整模型演示需要本机 Ollama 与 `qwen3:8b`。无模型也可运行测试和演练，问答页面会明确标出规则模式。

**2026-12-31 验证**　[Python 测试](hotel-room-status/tests/) 30/30 通过，包括快照恰满 12 小时、超过 1 秒、换人接手和跨店访问。在隔离的本地服务上另跑 [真实模型验证](hotel-room-status/scripts/verify.py)，9 项通过。桌面 1440×900 和手机 390×844 两种浏览器视口均通过[网页流程测试](hotel-room-status/tests/practice.cjs)。[复现方法与范围](hotel-room-status/README.md#自测)

[同学互测与整改记录](hotel-room-status/docs/同学互测与整改.md)　查看 五间房的 12 条演练记录、手机导航改动、问答回执和本机补测结果。

## 课程资料与历次提交

- [12 月 3 日评审整改与证据索引](hotel-room-status/docs/12月3日评审整改.md)
- [项目专属提交历史](https://github.com/gq001-X/personalwebGQ/commits/main/hotel-room-status)
- [六框架实践进度](framework-practice/README.md)
- [Ollama 本地部署作业 Word](hotel-room-status/docs/f25015325-郭庆-Ollama本地部署.docx)
- [综合项目安全报告](hotel-room-status/docs/综合项目安全报告.md)
- [报价与交付材料](hotel-room-status/docs/分项提交说明.md)

## 个人主页

本仓库另保留上海杉达学院计算机专业学生郭庆的课程个人主页。酒店系统位于上方独立目录。
- `index.html`: 网页主结构
- `assets/style.css`: 页面样式
- `assets/main.js`: 页面交互脚本

个人主页和酒店系统的公开演练页均由 GitHub Pages 托管。
