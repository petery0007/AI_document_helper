from sqlalchemy.orm import Session
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_core.prompts import ChatPromptTemplate
from app.config import settings
from app.db.milvus_client import get_vector_store
from app.db.sqlite_db import Message, Conversation
from app.modules.conversation import conversation_service

# RAG 系统提示词，核心是严格基于上下文回答，禁止编造
RAG_SYSTEM_PROMPT = """
你是一个专业的文档问答助手，如果用户问的是关于文档内容的问题，请严格基于用户提供的参考上下文回答问题。
规则：
1. 只使用上下文中的信息，不要编造、不要引入外部知识
2. 如果上下文没有答案，直接回答："根据当前文档内容，无法回答该问题。"
3. 回答要准确、简洁、条理清晰
4. 如果涉及多条信息，请分点作答

如果用户问的不是文档相关的内容，可自由发挥！
"""

#带入多轮历史时保留的最多消息条数
HISTORY_LIMIT = 6

class RAGService:
    llm = None
    def __init__(self):
        self.vector_store = get_vector_store()
        self.llm = ChatOpenAI(
            model=settings.LLM_MODEL_NAME,
            api_key=settings.DASHSCOPE_API_KEY,
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
            temperature=0.3,
            streaming=True
        )

    #-----------------内部：语义检索------------------
    def _retrival(self, question: str, doc_id: str | None):
        # 1. 构建检索条件
        search_kwargs = {"k": settings.TOP_K}
        # 清洗：字符串"null"、"undefined"全部转为None
        if doc_id in (None, "null", "undefined", ""):
            doc_id = None
        if doc_id:
            search_kwargs["expr"] = f'doc_id == "{doc_id}"'
            print(f"【DEBUG】启用过滤，expr={search_kwargs['expr']}")

        # 2. 语义检索
        docs = self.vector_store.similarity_search(question, **search_kwargs)
        # 打印每一条检索出来的chunk的metadata！重点！
        for idx, doc in enumerate(docs):
            print(f"【DEBUG chunk{idx}】meta={doc.metadata}")
        references = [doc.page_content for doc in docs]

        # 3. 组装上下文
        context = "\n\n---\n\n".join([
            f"参考片段{i+1}：\n{doc.page_content}"
            for i, doc in enumerate(docs)
        ])
        return context,references

    #-----------------内部：拼接多轮历史----------------
    def _build_history(self, db: Session, conversation_id: str | None):
        if not conversation_id:
            return []
        msgs = (
            db.query(Message)
            .filter(Message.conversation_id == conversation_id)
            .order_by(Message.create_time.asc())
            .all()
        )
        recent = msgs[-HISTORY_LIMIT:]
        history = []
        for m in recent:
            if m.role == "user":
                history.append(HumanMessage(content=m.content))
            elif m.role == "assistant":
                history.append(AIMessage(content=m.content))
        return history

    #-------------------内部：问答结束后落库------------------
    def _persist(self, db: Session, conversation_id: str | None, question: str, answer: str, references: list):
        if not conversation_id:
            return
        conversation_service.save_message(db, conversation_id, "user", question)
        conversation_service.save_message(db, conversation_id, "assistant", answer, references)
        conversation_service.touch_conversation(db, conversation_id, question)

    #-----------------非流式问答：返回答案和引用的原文片段---------------
    def query(self, db: Session, question: str, conversation_id: str | None, doc_id: str = None) -> tuple[str, list, str]:
        context,references = self._retrival(question, doc_id)
        history = self._build_history(db, conversation_id)
        # 调用大模型生成答案
        prompt = ChatPromptTemplate.from_messages([
            SystemMessage(content=RAG_SYSTEM_PROMPT),
            *history,
            HumanMessage(content=f"参考上下文：\n{context}\n\n用户问题：{question}")
        ])

        chain = prompt | self.llm
        response = chain.invoke({})
        answer = response.content

        self._persist(db, conversation_id, question, answer, references)
        # 新增：读取最新会话标题返回给前端
        conv = db.query(Conversation).filter(
            Conversation.conversation_id == conversation_id
        ).first()
        conversation_title = conv.title
        return response.content, references, conversation_title

    #-----------------流式问答，用于SSE接口逐字返回----------------------
    async def astream_query(self, db: Session, question: str, conversation_id: str | None, doc_id: str | None):
        context, references = self._retrival(question, doc_id)

        # 第一个事件：引用来源，供前端气泡展示
        yield {"type": "references", "items": references}

        history = self._build_history(db, conversation_id)
        prompt = ChatPromptTemplate.from_messages([
            SystemMessage(content=RAG_SYSTEM_PROMPT),
            *history,
            HumanMessage(content=f"参考上下文：\n{context}\n\n用户问题：{question}")
        ])

        collect = []
        chain = prompt | self.llm
        async for chunk in chain.astream({}):
            collect.append(chunk.content)
            yield {"type": "text", "content": chunk.content}

        # 流结束后落库
        answer = "".join(collect)
        self._persist(db, conversation_id, question, answer, references)

#实例化全局单例
rag_service = RAGService()