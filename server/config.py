# -*- coding: utf-8 -*-
"""
??????
??????Ollama LLM?Chroma????????
"""
import os


class Config:
    """?????"""
    # ---- Flask ???? ----
    SECRET_KEY = os.environ.get("SECRET_KEY", "enterprise-qa-secret-key-2024")

    # ---- MySQL 8 ????? ----
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "mysql+pymysql://root:root@localhost:3308/db_enterprise_qa?charset=utf8mb4"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False

    # ---- Ollama LLM ?? ----
    OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
    LLM_MODEL_NAME = "llama3.2:1b"               # ?????
    EMBEDDING_MODEL_NAME = "nomic-embed-text"  # ????

    # ---- Chroma ??????? ----
    CHROMA_PERSIST_DIR = os.path.join(os.path.dirname(__file__), "chroma_db")

    # ---- ?????? ----
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # ????16MB
