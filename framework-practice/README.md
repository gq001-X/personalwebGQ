# 青禾报销助手六框架实践

五个 Python 框架已在本机 Ollama 完成 11 次正常和对照运行。Dify 已备好素材，工作台搭建、发布和免登录复验待完成。[Dify 卡点说明](05-Dify/卡点说明.md)

各项共用[青禾报销制度](素材/报销制度说明.txt)。实测采用 Qwen3 8B、Qwen2.5 3B 和 Nomic Embed Text。课件采用 DeepSeek 与云端模型演示，这里使用本地模型执行同样的框架任务。课堂示例的 LiteLLM 网关 YAML 保留作配置说明。

| 实践 | 实测结论 |
| --- | --- |
| [01 LangChain](01-LangChain/小结.md) | 正常组三问正确。删掉工具后编造金额与礼品条款 |
| [02 LangGraph](02-LangGraph/小结.md) | 正常审核拦截礼品推断并转人工。改松后错误答复进入发布节点 |
| [03 LlamaIndex](03-LlamaIndex/小结.md) | 100、300、1200 三组均答对。出处分别来自 6、2、1 段索引 |
| [04 CrewAI](04-CrewAI/减员对比.md) | 保留三岗位原始日志。减员组把未知误写为禁止报销 |
| [05 Dify](05-Dify/卡点说明.md) | 缺可编辑的工作台，尚无发布链接或页面截图 |
| [06 LiteLLM](06-LiteLLM/小结.md) | 两个模型各运行三问并返回 Token。Qwen2.5 漏答审批，代码只改变 MODEL |

[实践记录表](实践记录表.csv)记录从启动进程到程序退出的实测用时，单位为分钟，取正常组，LiteLLM 记录两次合计。冷启动、并行负载和模型切换会影响用时。[总小结](总小结.md)据此分析选型。图片基于完整真实终端输出转录，[原始运行记录](运行证据/)保留供核对。

在 Python 3.12 的独立环境安装仓库中的依赖后，启动 Ollama 并拉取 `qwen3:8b`、`qwen2.5:3b` 与 `nomic-embed-text`。从编号目录运行其中的 Python 文件。若只下载提交包，先下载[制度文件](素材/报销制度说明.txt)并复制到对应脚本旁，仓库版本可直接找到共享素材。

```powershell
python -m pip install -r requirements-local.txt
ollama pull qwen3:8b
ollama pull qwen2.5:3b
ollama pull nomic-embed-text
```

重跑对照时，分别设置 `LAB_NO_TOOL=1`、`LAB_LOOSE_REVIEW=1`、`LAB_CHUNK_SIZE=100` 或 `1200`、`LAB_NO_REVIEWER=1`。LiteLLM 的第一轮将 MODEL 设为 `ollama_chat/qwen3:8b`，第二轮只改为 `ollama_chat/qwen2.5:3b`。

阶段提交包采用课件的六个编号目录，只在 Dify 目录放置课件允许的卡点说明。获得 Dify 工作台后需补真实发布链接、三张截图和小结，并以实测数据更新总表。
