"""用真实向量检索回答制度三问，并打印 source_nodes。"""
import os

from llama_index.core import Document, Settings, VectorStoreIndex
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.prompts import PromptTemplate
from llama_index.embeddings.ollama import OllamaEmbedding
from llama_index.llms.ollama import Ollama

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


def main() -> None:
    """默认切分 300，另外实测 100 和 1200。"""
    # 三组只改 chunk_size，重叠固定为 30。
    chunk_size = int(os.getenv("LAB_CHUNK_SIZE", "300"))
    embedding = os.getenv("LAB_EMBED_MODEL", "nomic-embed-text")
    Settings.embed_model = OllamaEmbedding(model_name=embedding, base_url=MODEL_BASE)
    Settings.llm = Ollama(model="qwen3:8b", base_url=MODEL_BASE, request_timeout=120, temperature=0, thinking=False)
    splitter = SentenceSplitter(chunk_size=chunk_size, chunk_overlap=30)
    doc = Document(text=POLICY, metadata={"来源": "报销制度说明.txt"})
    nodes = splitter.get_nodes_from_documents([doc])
    engine = VectorStoreIndex(nodes).as_query_engine(
        similarity_top_k=3,
        text_qa_template=PromptTemplate(
            "只依据以下原文回答问题。问题若在原文无依据，回答「文档未提及，建议咨询财务部。」"
            "没有条款仅表示未知，不能据此说允许或禁止报销。"
            "有依据则说明结论并逐字引用相关条款，不猜测。\n原文：{context_str}\n问题：{query_str}\n答："
        ),
    )
    print(f"模型：qwen3:8b | 向量模型：{embedding} | chunk_size={chunk_size} | 片段数={len(nodes)}")
    for question in QUESTIONS:
        response = engine.query(question)
        print("问：", question)
        print("答：", response)
        print("source_nodes：")
        for i, item in enumerate(response.source_nodes, 1):
            excerpt = item.node.get_content().replace("\n", " | ")
            print(f"  {i}. {item.node.metadata['来源']}：{excerpt}")


if __name__ == "__main__":
    main()
