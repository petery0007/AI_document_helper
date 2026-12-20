from app.config import settings
from langchain_openai import ChatOpenAI
from langchain_community.embeddings import DashScopeEmbeddings
from langchain_core.messages import HumanMessage, SystemMessage

# 1. 测试大模型对话
def test_chat_model():
    llm = ChatOpenAI(
        model=settings.LLM_MODEL_NAME,
        api_key=settings.DASHSCOPE_API_KEY,
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        temperature=0.7
    )
    messages = [
        SystemMessage(content="你是一个智能助手，请用简洁的中文回答问题。"),
        HumanMessage(content="你好，请告诉我你具体是什么模型，能做些什么。")
    ]
    response = llm.invoke(messages)
    print("✅ 大模型调用成功：", response.content)

# 2. 测试文本嵌入
def test_embedding():
    embeddings = DashScopeEmbeddings(
        model=settings.EMBEDDING_MODEL_NAME,
        dashscope_api_key=settings.DASHSCOPE_API_KEY
    )
    vector = embeddings.embed_query("测试文本嵌入功能")
    print(f"✅ 嵌入成功，向量维度：{len(vector)}")
    print(f"前5个值：{vector[:5]}")

if __name__ == "__main__":
    test_chat_model()
    print("-" * 50)
    test_embedding()
