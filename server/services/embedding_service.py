# -*- coding: utf-8 -*-
"""
嵌入向量服务
负责将文档文本向量化并存入Chroma向量库，以及查询相似文档
"""
import json
import chromadb
from chromadb.config import Settings
from flask import current_app


class EmbeddingService:
    """嵌入向量服务类 —— 管理Chroma向量库的增删改查"""

    def __init__(self, app=None):
        self.client = None
        self.collection = None
        if app:
            self.init_app(app)

    def init_app(self, app):
        """初始化Chroma客户端和集合"""
        persist_dir = app.config.get('CHROMA_PERSIST_DIR', './chroma_db')
        self.client = chromadb.PersistentClient(
            path=persist_dir,
            settings=Settings(anonymized_telemetry=False)
        )
        # 获取或创建集合，集合名称为 enterprise_qa
        self.collection = self.client.get_or_create_collection(
            name='enterprise_qa',
            metadata={'description': '企业知识库问答向量集合'}
        )

    def add_documents(self, kb_id, documents):
        """
        将文档列表添加到向量库
        :param kb_id: 知识库ID
        :param documents: 文档对象列表，每个对象需有 id、title、content 属性
        """
        if not self.collection:
            return

        ids = []
        metadatas = []
        texts = []

        for doc in documents:
            doc_id = f"doc_{kb_id}_{doc.id}"
            ids.append(doc_id)
            metadatas.append({
                'doc_id': doc.id,
                'kb_id': kb_id,
                'title': doc.title,
                'file_type': doc.file_type,
            })
            texts.append(doc.content or "")

        if texts:
            self.collection.add(
                documents=texts,
                metadatas=metadatas,
                ids=ids
            )

    def delete_documents(self, kb_id, doc_ids=None):
        """
        从向量库删除文档
        :param kb_id: 知识库ID
        :param doc_ids: 文档ID列表，为None则删除该知识库全部文档
        """
        if not self.collection:
            return

        if doc_ids:
            for did in doc_ids:
                self.collection.delete(ids=[f"doc_{kb_id}_{did}"])
        else:
            # 删除该知识库所有文档
            all_docs = self.collection.get(
                where={'kb_id': kb_id}
            )
            if all_docs and all_docs['ids']:
                self.collection.delete(ids=all_docs['ids'])

    def search_similar(self, query, kb_id=None, top_k=3):
        """
        查询与问题最相似的前 k 个文档
        :param query: 用户问题文本
        :param kb_id: 可选，限定知识库范围
        :param top_k: 返回结果数量
        :return: 相似文档列表，每个元素包含 content 和 metadata
        """
        if not self.collection:
            return []

        where_filter = {'kb_id': kb_id} if kb_id else None

        results = self.collection.query(
            query_texts=[query],
            n_results=top_k,
            where=where_filter
        )

        docs = []
        if results and results['documents'] and results['documents'][0]:
            for i in range(len(results['documents'][0])):
                docs.append({
                    'content': results['documents'][0][i],
                    'metadata': results['metadatas'][0][i] if results['metadatas'] else {},
                    'distance': results['distances'][0][i] if results.get('distances') else None,
                })
        return docs

    def get_collection_stats(self):
        """获取向量库统计信息"""
        if not self.collection:
            return {'count': 0}
        return {'count': self.collection.count()}

    def get_kb_vector_count(self, kb_id):
        """获取指定知识库的向量数量"""
        if not self.collection:
            return 0
        result = self.collection.get(where={'kb_id': kb_id})
        return len(result['ids']) if result and result['ids'] else 0
