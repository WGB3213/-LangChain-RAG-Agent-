# -*- coding: utf-8 -*-
"""
问答模块 —— 用户提问，RAG检索并生成回答
"""
import json
from flask import Blueprint, request, jsonify, current_app, Response, stream_with_context
from models import db, QARecord, Document, KnowledgeBase
from routes.auth import login_required
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough, RunnableMap

qa_bp = Blueprint('qa', __name__, url_prefix='/api/qa')


@qa_bp.route('/ask', methods=['POST'])
@login_required
def ask_question():
    """
    提问接口 —— 核心RAG流程：
    1. 接收用户问题
    2. 向量检索相似文档
    3. LLM生成回答
    4. 记录问答日志
    """
    data = request.get_json()
    if not data or not data.get('question'):
        return jsonify({'code': 400, 'message': '请输入问题'}), 400

    question = data['question'].strip()
    kb_id = data.get('kb_id')

    try:
        embedding_service = current_app.embedding_service
        rag_service = current_app.rag_service

        similar_docs = embedding_service.search_similar(question, kb_id=kb_id, top_k=3)

        if not similar_docs:
            answer = "抱歉，在知识库中未找到与您问题相关的内容。请尝试换个问法或联系管理员添加相关文档。"
        else:
            try:
                answer = rag_service.generate_answer(question, similar_docs)
            except Exception as llm_error:
                current_app.logger.warning(f"LLM调用失败，使用模拟模式: {llm_error}")
                doc_titles = []
                doc_contents = []
                for i, doc in enumerate(similar_docs, 1):
                    title = doc.get('metadata', {}).get('title', f'文档{i}')
                    content = doc.get('content', '')[:200] if doc.get('content') else ''
                    doc_titles.append(title)
                    doc_contents.append(content)
                
                if doc_contents:
                    context_summary = "\n".join([f"- {t}: {c[:100]}..." for t, c in zip(doc_titles, doc_contents) if c])
                    answer = f"【模拟回答】\n\n基于检索到的文档内容，关于您的问题「{question}」，以下是相关信息：\n\n{context_summary}\n\n（注：当前Ollama模型服务不可用，此为模拟回答。请确保Ollama服务已启动并拉取了所需模型。）"
                else:
                    answer = f"【模拟回答】\n\n针对您的问题「{question}」，未检索到相关文档内容。\n\n（注：当前Ollama模型服务不可用，此为模拟回答。请确保Ollama服务已启动并拉取了所需模型。）"

        sources_json = json.dumps([
            {'title': d['metadata'].get('title', ''), 'id': d['metadata'].get('doc_id', '')}
            for d in similar_docs
        ], ensure_ascii=False) if similar_docs else None

        record = QARecord(
            user_id=request.current_user_id,
            kb_id=kb_id,
            question=question,
            answer=answer,
            sources=sources_json,
        )
        db.session.add(record)
        db.session.commit()

        return jsonify({
            'code': 200,
            'message': '回答成功',
            'data': {
                'id': record.id,
                'question': question,
                'answer': answer,
                'sources': similar_docs,
                'create_time': record.create_time.strftime('%Y-%m-%d %H:%M:%S'),
            }
        })

    except Exception as e:
        current_app.logger.error(f"问答服务异常: {e}")
        return jsonify({'code': 500, 'message': '抱歉，回答生成失败，请稍后重试。'}), 500


@qa_bp.route('/ask-stream', methods=['POST'])
@login_required
def ask_question_stream():
    """
    流式提问接口 —— 支持SSE（Server-Sent Events）流式返回
    """
    data = request.get_json()
    if not data or not data.get('question'):
        return jsonify({'code': 400, 'message': '请输入问题'}), 400

    question = data['question'].strip()
    kb_id = data.get('kb_id')

    embedding_service = current_app.embedding_service
    rag_service = current_app.rag_service

    similar_docs = embedding_service.search_similar(question, kb_id=kb_id, top_k=3)

    def generate():
        """生成器函数 —— 逐块输出回答文本"""
        if not similar_docs:
            yield "data: 抱歉，在知识库中未找到与您问题相关的内容。\n\n"
        else:
            try:
                prompt = ChatPromptTemplate.from_template(
                    "你是一个专业的企业知识库问答助手。请基于以下提供的文档内容回答问题。\n\n"
                    "检索到的相关文档：\n{context}\n\n"
                    "用户问题：{question}\n\n请用中文回答："
                )

                def format_ctx(docs):
                    parts = []
                    for i, d in enumerate(docs, 1):
                        parts.append(f"[文档 {i}] {d['metadata'].get('title', '未知')}\n{d.get('content', '')}")
                    return "\n\n".join(parts)

                chain = (
                    RunnableMap({
                        'context': lambda x: format_ctx(x['context_docs']),
                        'question': lambda x: x['question'],
                    })
                    | prompt
                    | rag_service.llm
                    | StrOutputParser()
                )

                for chunk in chain.stream({
                    'question': question,
                    'context_docs': similar_docs,
                }):
                    if chunk:
                        yield f"data: {chunk}\n\n"
            except Exception as llm_error:
                current_app.logger.warning(f"LLM流式调用失败，使用模拟模式: {llm_error}")
                doc_titles = []
                doc_contents = []
                for i, doc in enumerate(similar_docs, 1):
                    title = doc.get('metadata', {}).get('title', f'文档{i}')
                    content = doc.get('content', '')[:200] if doc.get('content') else ''
                    doc_titles.append(title)
                    doc_contents.append(content)
                
                if doc_contents:
                    context_summary = "\n".join([f"- {t}: {c[:100]}..." for t, c in zip(doc_titles, doc_contents) if c])
                    mock_answer = f"【模拟回答】\n\n基于检索到的文档内容，关于您的问题「{question}」，以下是相关信息：\n\n{context_summary}\n\n（注：当前Ollama模型服务不可用，此为模拟回答。）"
                else:
                    mock_answer = f"【模拟回答】\n\n针对您的问题「{question}」，未检索到相关文档内容。\n\n（注：当前Ollama模型服务不可用，此为模拟回答。）"
                
                for chunk in mock_answer:
                    yield f"data: {chunk}\n\n"

        yield "data: [DONE]\n\n"

    return Response(
        stream_with_context(generate()),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no',
        }
    )


@qa_bp.route('/history', methods=['GET'])
@login_required
def get_history():
    """获取问答历史记录"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    query = QARecord.query
    if request.current_role != 'admin':
        query = query.filter_by(user_id=request.current_user_id)

    query = query.order_by(QARecord.create_time.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'code': 200,
        'data': {
            'items': [r.to_dict() for r in pagination.items],
            'total': pagination.total,
            'page': pagination.page,
            'per_page': pagination.per_page,
            'pages': pagination.pages,
        }
    })


@qa_bp.route('/<int:record_id>/feedback', methods=['PUT'])
@login_required
def submit_feedback(record_id):
    """提交问答反馈（有用/无用）"""
    record = QARecord.query.get(record_id)
    if not record:
        return jsonify({'code': 404, 'message': '记录不存在'}), 404

    if request.current_role != 'admin' and record.user_id != request.current_user_id:
        return jsonify({'code': 403, 'message': '无权操作'}), 403

    data = request.get_json()
    feedback = data.get('feedback')
    if feedback not in [0, 1]:
        return jsonify({'code': 400, 'message': '反馈值无效（0-无用，1-有用）'}), 400

    record.feedback = feedback
    db.session.commit()
    return jsonify({'code': 200, 'message': '反馈成功'})


@qa_bp.route('/<int:record_id>', methods=['DELETE'])
@login_required
def delete_record(record_id):
    """删除问答记录"""
    record = QARecord.query.get(record_id)
    if not record:
        return jsonify({'code': 404, 'message': '记录不存在'}), 404

    if request.current_role != 'admin' and record.user_id != request.current_user_id:
        return jsonify({'code': 403, 'message': '无权操作'}), 403

    db.session.delete(record)
    db.session.commit()
    return jsonify({'code': 200, 'message': '删除成功'})


@qa_bp.route('/hot-questions', methods=['GET'])
@login_required
def get_hot_questions():
    """获取热门问题（按提问次数统计）"""
    from sqlalchemy import func

    query = db.session.query(
        QARecord.question,
        func.count(QARecord.id).label('count')
    )

    if request.current_role != 'admin':
        query = query.filter(QARecord.user_id == request.current_user_id)

    results = query.group_by(QARecord.question).order_by(
        func.count(QARecord.id).desc()
    ).limit(10).all()

    return jsonify({
        'code': 200,
        'data': [{'question': r[0], 'count': r[1]} for r in results]
    })