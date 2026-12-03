# 课堂实践示例（简化版）：运行前先在同目录建 .env，写入 DEEPSEEK_API_KEY=你的Key
# 并把第 10 页下载的《报销制度说明.txt》放在同目录（LlamaIndex 那份放 data 文件夹）。
# 代码开头都有 load_dotenv() 读 Key；每份末尾都写了「预期输出」，对得上就是成功。

# 需要：pip install -U litellm python-dotenv ；Key 放在 .env 或系统环境变量里
from dotenv import load_dotenv
load_dotenv()

from litellm import completion

# 实践第 3 步：只改下面这一行的 model 值（并在 .env 里放对应厂商的 Key），其余代码不动。
# 第一次使用 deepseek/deepseek-chat；第二次只改 MODEL。
MODEL = "dashscope/qwen-plus"

for question in ["出差住宿标准是多少？", "3000 元的报销谁审批？", "给客户买的礼品能报销吗？"]:
    print("问：", question)
    resp = completion(
        model=MODEL,
        messages=[{"role": "system", "content": "只依据制度回答；无依据时说文档未提及。\n" + open("报销制度说明.txt", encoding="utf-8").read()}, {"role": "user", "content": question}],
    )
    print(resp.choices[0].message.content)
    print("本次用量：", resp.usage)
# 预期输出：打印出一句关于住宿报销的回答和 token 用量；换成另一家模型后同样能打印，就是成功。
