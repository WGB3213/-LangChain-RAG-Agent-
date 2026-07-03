# -*- coding: utf-8 -*-
"""
RAG问答服务
基于LangChain实现检索增强生成(Retrieval Augmented Generation)流程：
用户问题 -> 向量检索 -> 上下文组装 -> LLM生成 -> 返回答案
"""
from flask import current_app
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough, RunnableMap


# RAG提示词模板：指导LLM基于检索到的文档内容回答问题
RAG_PROMPT_TEMPLATE = """你是一个专业的企业知识库问答助手。请基于以下提供的文档内容回答问题。

注意：
1. 如果文档内容与问题相关，请用中文给出详细、准确的回答
2. 如果文档内容不足以回答问题，请如实说明，不要编造信息
3. 引用文档时标注出处

检索到的相关文档：
{context}

用户问题：{question}

请用中文回答："""


class RAGService:
    """RAG问答服务类 —— 整合LLM和向量检索，实现智能问答"""

    def __init__(self, app=None):
        self.llm = None
        self.embeddings = None
        if app:
            self.init_app(app)

    def init_app(self, app):
        """初始化Ollama LLM和嵌入模型"""
        base_url = app.config.get('OLLAMA_BASE_URL', 'http://localhost:11434')
        llm_model = app.config.get('LLM_MODEL_NAME', 'qwen3:4b')
        embedding_model = app.config.get('EMBEDDING_MODEL_NAME', 'qwen3-embedding:4b')

        # 初始化大语言模型 (通过 Ollama)
        self.llm = ChatOllama(
            base_url=base_url,
            model=llm_model,
            temperature=0.3,
            top_k=10,
            top_p=0.9,
        )

        # 初始化嵌入模型 (用于向量化检索)
        self.embeddings = OllamaEmbeddings(
            base_url=base_url,
            model=embedding_model,
        )

    def build_rag_chain(self):
        """
        构建RAG处理链
        使用 LangChain 的 Runnable 接口串联
        """
        prompt = ChatPromptTemplate.from_template(RAG_PROMPT_TEMPLATE)
        chain = (
            RunnableMap({
                'context': lambda x: self._format_context(x.get('context_docs', [])),
                'question': lambda x: x.get('question', ''),
            })
            | prompt
            | self.llm
            | StrOutputParser()
        )
        return chain

    def _format_context(self, docs):
        """将检索到的文档列表格式化为上下文文本"""
        if not docs:
            return "未找到相关文档。"
        parts = []
        for i, doc in enumerate(docs, 1):
            title = doc.get('metadata', {}).get('title', '未知文档')
            content = doc.get('content', '')
            parts.append(f"[文档 {i}] {title}\n{content}")
        return "\n\n".join(parts)

    def generate_answer(self, question, context_docs):
        """
        根据问题和检索到的文档生成回答
        :param question: 用户问题
        :param context_docs: 向量检索返回的相关文档列表
        :return: 生成的回答文本
        """
        chain = self.build_rag_chain()
        answer = chain.invoke({
            'question': question,
            'context_docs': context_docs,
        })
        return answer

    def generate_stream(self, question, context_docs):
        """
        流式生成回答（同步版本逐块输出）
        :param question: 用户问题
        :param context_docs: 相关文档列表
        :yield: 逐块生成的文本
        """
        prompt = ChatPromptTemplate.from_template(RAG_PROMPT_TEMPLATE)

        def format_ctx(docs):
            parts = []
            for i, d in enumerate(docs, 1):
                title = d['metadata'].get('title', '未知')
                parts.append(f"[文档 {i}] {title}\n{d.get('content', '')}")
            return "\n\n".join(parts)

        chain = (
            RunnableMap({
                'context': lambda x: format_ctx(x['context_docs']),
                'question': lambda x: x['question'],
            })
            | prompt
            | self.llm
            | StrOutputParser()
        )

        for chunk in chain.stream({
            'question': question,
            'context_docs': context_docs,
        }):
            yield chunk