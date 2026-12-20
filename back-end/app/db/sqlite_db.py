import os
from sqlalchemy import create_engine, Column, String, DateTime, Integer, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
from app.config import settings

# 基于当前文件位置，计算项目根目录的绝对路径，彻底避免相对路径问题
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DIR = os.path.join(BASE_DIR, "data")
# 自动创建 data 目录，不存在就新建
os.makedirs(DATA_DIR, exist_ok=True)

# 拼接 SQLite 绝对路径
DB_PATH = os.path.join(DATA_DIR, "docsmart.db")
engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# 文档元数据表
class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    doc_id = Column(String(64), unique=True, index=True)
    filename = Column(String(255))
    file_type = Column(String(32))
    upload_time = Column(DateTime, default=datetime.now)
    chunk_count = Column(Integer, default=0)
    status = Column(String(32), default="processing")

# 会话表
class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(String(64), unique=True, index=True)
    title = Column(String(255), default="新对话")  # 首条问题自动生成标题
    doc_id = Column(String(64), nullable=True)  # 绑定的文档ID，null表示全库
    create_time = Column(DateTime, default=datetime.now)
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now)

# 消息表
class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(String(64), unique=True, index=True)
    conversation_id = Column(String(64), index=True)
    role = Column(String(32))  # user / assistant
    content = Column(Text)
    references = Column(Text, nullable=True)  # JSON字符串存储引用片段
    create_time = Column(DateTime, default=datetime.now)

# 创建所有表
def init_db():
    Base.metadata.create_all(bind=engine)

# 获取数据库会话
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
