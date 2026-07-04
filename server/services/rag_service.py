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
        self.use_mock = False
        if app:
            self.init_app(app)

    def init_app(self, app):
        """初始化Ollama LLM和嵌入模型"""
        base_url = app.config.get('OLLAMA_BASE_URL', 'http://localhost:11434')
        llm_model = app.config.get('LLM_MODEL_NAME', 'qwen3:4b')
        embedding_model = app.config.get('EMBEDDING_MODEL_NAME', 'qwen3-embedding:4b')

        try:
            self.llm = ChatOllama(
                base_url=base_url,
                model=llm_model,
                temperature=0.3,
                top_k=10,
                top_p=0.9,
            )

            self.embeddings = OllamaEmbeddings(
                base_url=base_url,
                model=embedding_model,
            )
        except Exception as e:
            current_app.logger.warning(f"Ollama初始化失败，使用模拟模式: {e}")
            self.use_mock = True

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
        if self.use_mock:
            return self._mock_generate(question, context_docs)
        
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
        if self.use_mock:
            mock_answer = self._mock_generate(question, context_docs)
            for chunk in mock_answer:
                yield chunk
            return
        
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

    def _mock_generate(self, question, context_docs):
        """
        模拟生成回答（当Ollama不可用时）
        :param question: 用户问题
        :param context_docs: 相关文档列表
        :return: 模拟回答文本
        """
        doc_titles = []
        doc_contents = []
        for i, doc in enumerate(context_docs, 1):
            title = doc.get('metadata', {}).get('title', f'文档{i}')
            content = doc.get('content', '')[:200] if doc.get('content') else ''
            doc_titles.append(title)
            doc_contents.append(content)
        
        if doc_contents:
            context_summary = "\n".join([f"- {t}: {c[:100]}..." for t, c in zip(doc_titles, doc_contents) if c])
            return f"【模拟回答】\n\n基于检索到的文档内容，关于您的问题「{question}」，以下是相关信息：\n\n{context_summary}\n\n（注：当前Ollama模型服务不可用，此为模拟回答。请确保Ollama服务已启动并拉取了所需模型。）"
        else:
            return f"【模拟回答】\n\n针对您的问题「{question}」，未检索到相关文档内容。\n\n（注：当前Ollama模型服务不可用，此为模拟回答。请确保Ollama服务已启动并拉取了所需模型。）"