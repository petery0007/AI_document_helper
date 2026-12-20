import os
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader
from docx2txt import process as docx_process
from app.config import settings

class DocumentParser:
    def __init__(self):
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            separators=["\n\n", "\n", "。", "！", "？", " ", ""]
        )

    def parse_file(self, file_path: str, filename: str) -> list[dict]:
        """解析文件，返回切分后的文本块列表，附带元数据"""
        file_ext = os.path.splitext(filename)[1].lower()

        # 读取不同格式的文本
        if file_ext == ".pdf":
            text = self._read_pdf(file_path)
        elif file_ext in [".docx", ".doc"]:
            text = self._read_docx(file_path)
        elif file_ext == ".txt":
            text = self._read_txt(file_path)
        else:
            raise ValueError(f"不支持的文件格式: {file_ext}")

        # 文本切分
        chunks = self.text_splitter.split_text(text)

        # 封装带元数据的块
        chunk_list = []
        for idx, chunk in enumerate(chunks):
            chunk_list.append({
                "content": chunk,
                "metadata": {
                    "filename": filename,
                    "chunk_index": idx,
                    "total_chunks": len(chunks)
                }
            })
        return chunk_list

    def _read_pdf(self, file_path: str) -> str:
        reader = PdfReader(file_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text.strip()

    def _read_docx(self, file_path: str) -> str:
        return docx_process(file_path).strip()

    def _read_txt(self, file_path: str) -> str:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read().strip()
