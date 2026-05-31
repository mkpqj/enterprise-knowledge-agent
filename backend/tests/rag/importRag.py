import os
import sys
from pathlib import Path

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.ai.rag.chromaClient import hand_book_vector_store, client
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader, TextLoader


documents = []

try:
    client.delete_collection("handbook")
except Exception:
    pass

client.get_or_create_collection("handbook")

handbook_markdown_path = Path("./resource/EmployeeHandbook_zh.md")
handbook_pdf_path = Path("./resource/EmployeeHandbook.pdf")

if handbook_markdown_path.exists():
    loader = TextLoader(str(handbook_markdown_path), encoding="utf-8")
else:
    loader = PyPDFLoader(str(handbook_pdf_path))

documents.extend(loader.load())


text_splitter = RecursiveCharacterTextSplitter(
    # Set a really small chunk size, just to show.
    chunk_size=100,
    chunk_overlap=20,
    length_function=len,
    is_separator_regex=False,
)
# docs = text_splitter.create_documents([text])
docs = text_splitter.split_documents(documents)



hand_book_vector_store.add_documents(docs)

result = hand_book_vector_store.similarity_search("年假", k=5)

print(result)
