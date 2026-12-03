# 青禾报销助手六框架实践

五个 Python 实验根据课件下载样例改写，以同一份[报销制度](素材/报销制度说明.txt)和同样的住宿、3000 元审批、礼品问题检查结果。住宿标准为一线城市 500 元每晚、二线城市 350 元每晚。3000 元由财务经理审批。礼品题应回答“文档未提及”。

当前五个 Python 文件通过语法检查。运行截图、模型输出、切分表、对照小结和 Dify 发布证据待实测。记录表标明待测项目。

| 实践 | 运行与对照 | 最终证据 |
| --- | --- | --- |
| 01 LangChain | 运行 `langchain_agent.py`，再设置 `LAB_NO_TOOL=1` 重跑 | 正常和删工具截图，小结 |
| 02 LangGraph | 运行 `langgraph_flow.py`，再设置 `LAB_LOOSE_REVIEW=1` 重跑 | 正常和审核改松截图、四节点状态图、小结 |
| 03 LlamaIndex | 在 `data/` 放入制度，运行 `llamaindex_rag.py`；用 `LAB_CHUNK_SIZE` 分别跑 100、300、1200 | 带出处截图、三行切分对比、小结 |
| 04 CrewAI | 运行 `crewai_team.py`，再设置 `LAB_NO_REVIEWER=1` 重跑 | 三岗位全过程日志、减员对比、小结 |
| 05 Dify | 按[操作清单](05-Dify/dify_操作清单.md)建立知识库与 Chatflow | 免登录发布链接、画布、知识库、三问截图和小结 |
| 06 LiteLLM | 同一代码先将 MODEL 设为 DeepSeek，再只改 MODEL 为 Qwen | 两次含 Token 输出截图、代码差异截图、YAML 和小结 |

Python 实验从各自目录运行。按课件安装对应框架和 `python-dotenv`，将制度复制到对应目录，LlamaIndex 放到 `data/`。凭证通过本地环境变量或本地 `.env` 提供。PowerShell 设置实验变量可用 `$env:LAB_NO_TOOL = '1'`，恢复正常用 `Remove-Item Env:LAB_NO_TOOL`，其余变量同理。

完成对照后填写[实践记录表](实践记录表.csv)。总小结需 300–500 字，引用实际用时、礼品题结果和出处表现。各项小结需 100–150 字。最终将六个编号目录、记录表和总小结按课件第 15 页结构打包为 `f25015325-郭庆-框架实践.zip`，上传方式按老师课堂通知。
