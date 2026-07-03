# -*- coding: utf-8 -*-
"""
文档管理模块 —— 文档的增删改查、文件上传解析、向量化同步
"""
import os
import json
import uuid
from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename
from models import db, Document
from routes.auth import login_required, admin_required
from services.file_parser import FileParser

document_bp = Blueprint('document', __name__, url_prefix='/api/document')

# 允许上传的文件扩展名
ALLOWED_EXTENSIONS = {'.txt', '.md', '.pdf', '.docx', '.doc'}


def allowed_file(filename):
    """检查文件扩展名是否允许"""
    ext = os.path.splitext(filename)[1].lower()
    return ext in ALLOWED_EXTENSIONS


def sync_to_vector_store(kb_id, documents, action='add'):
    """将文档同步到Chroma向量库（供其他模块调用）"""
    try:
        embedding_service = current_app.embedding_service
        if action == 'add':
            embedding_service.add_documents(kb_id, documents)
        elif action == 'delete':
            doc_ids = [d.id for d in documents] if documents else None
            embedding_service.delete_documents(kb_id, doc_ids)
    except Exception as e:
        current_app.logger.error(f"向量库同步失败: {e}")


@document_bp.route('', methods=['GET'])
@login_required
def list_documents():
    """获取文档列表（按知识库筛选）"""
    kb_id = request.args.get('kb_id', type=int)
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    keyword = request.args.get('keyword', '', type=str).strip()

    query = Document.query.filter_by(status=1)

    if kb_id:
        query = query.filter_by(kb_id=kb_id)
    if keyword:
        query = query.filter(Document.title.like(f'%{keyword}%'))

    query = query.order_by(Document.create_time.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    items = []
    for doc in pagination.items:
        d = doc.to_dict()
        # 截断过长内容
        if d.get('content') and len(d['content']) > 200:
            d['content_preview'] = d['content'][:200] + '...'
        else:
            d['content_preview'] = d.get('content', '')
        items.append(d)

    return jsonify({
        'code': 200,
        'data': {
            'items': items,
            'total': pagination.total,
            'page': pagination.page,
            'per_page': pagination.per_page,
            'pages': pagination.pages,
        }
    })


@document_bp.route('/<int:doc_id>', methods=['GET'])
@login_required
def get_document(doc_id):
    """获取单个文档详情"""
    doc = Document.query.get(doc_id)
    if not doc or doc.status != 1:
        return jsonify({'code': 404, 'message': '文档不存在'}), 404
    return jsonify({'code': 200, 'data': doc.to_dict()})


@document_bp.route('', methods=['POST'])
@login_required
@admin_required
def create_document():
    """创建文档（手动输入文本内容）并同步到向量库（管理员）"""
    data = request.get_json()
    if not data or not data.get('title') or not data.get('kb_id'):
        return jsonify({'code': 400, 'message': '请填写文档标题和所属知识库'}), 400

    doc = Document(
        kb_id=data['kb_id'],
        title=data['title'].strip(),
        content=data.get('content', ''),
        file_type=data.get('file_type', 'text'),
    )
    db.session.add(doc)
    db.session.flush()

    # 同步到向量库
    sync_to_vector_store(doc.kb_id, [doc], action='add')

    db.session.commit()
    return jsonify({'code': 200, 'message': '创建成功', 'data': doc.to_dict()})


@document_bp.route('/upload', methods=['POST'])
@login_required
@admin_required
def upload_document():
    """
    上传文档文件接口（管理员）
    支持格式: .txt, .md, .pdf, .docx, .doc
    流程：上传文件 -> 解析文本内容 -> 存入数据库 -> 同步到向量库
    """
    # 检查是否有文件
    if 'file' not in request.files:
        return jsonify({'code': 400, 'message': '请选择要上传的文件'}), 400

    file = request.files['file']
    if not file or file.filename == '':
        return jsonify({'code': 400, 'message': '文件名不能为空'}), 400

    # 检查文件类型
    if not allowed_file(file.filename):
        return jsonify({'code': 400, 'message': f'不支持的文件格式，支持: {", ".join(ALLOWED_EXTENSIONS)}'}), 400

    kb_id = request.form.get('kb_id', type=int)
    if not kb_id:
        return jsonify({'code': 400, 'message': '请指定所属知识库'}), 400

    try:
        # 安全保存文件到上传目录
        original_name = secure_filename(file.filename)
        ext = os.path.splitext(original_name)[1].lower()
        saved_name = f"{uuid.uuid4().hex}{ext}"
        upload_dir = current_app.config.get('UPLOAD_FOLDER', 'uploads')
        os.makedirs(upload_dir, exist_ok=True)
        save_path = os.path.join(upload_dir, saved_name)
        file.save(save_path)

        # 解析文件内容
        content, file_type = FileParser.parse(save_path)

        # 使用文件名（不含扩展名）作为文档标题
        title = os.path.splitext(original_name)[0]

        # 创建文档记录
        doc = Document(
            kb_id=kb_id,
            title=title,
            content=content,
            file_type=file_type,
            file_path=saved_name,
        )
        db.session.add(doc)
        db.session.flush()

        # 同步到向量库
        sync_to_vector_store(doc.kb_id, [doc], action='add')

        db.session.commit()

        return jsonify({
            'code': 200,
            'message': f'文档「{title}」上传并解析成功',
            'data': doc.to_dict(),
        })

    except Exception as e:
        current_app.logger.error(f"文档上传解析失败: {e}")
        return jsonify({'code': 500, 'message': f'文档解析失败: {str(e)}'}), 500


@document_bp.route('/<int:doc_id>', methods=['PUT'])
@login_required
@admin_required
def update_document(doc_id):
    """更新文档并重新同步向量库（管理员）"""
    doc = Document.query.get(doc_id)
    if not doc:
        return jsonify({'code': 404, 'message': '文档不存在'}), 404

    data = request.get_json()
    if data.get('title'):
        doc.title = data['title'].strip()
    if 'content' in data:
        doc.content = data['content']
    if 'file_type' in data:
        doc.file_type = data['file_type']

    db.session.flush()

    # 重新同步：先删后加
    sync_to_vector_store(doc.kb_id, [doc], action='delete')
    sync_to_vector_store(doc.kb_id, [doc], action='add')

    db.session.commit()
    return jsonify({'code': 200, 'message': '更新成功', 'data': doc.to_dict()})


@document_bp.route('/<int:doc_id>', methods=['DELETE'])
@login_required
@admin_required
def delete_document(doc_id):
    """删除文档并从向量库移除（管理员）"""
    doc = Document.query.get(doc_id)
    if not doc:
        return jsonify({'code': 404, 'message': '文档不存在'}), 404

    doc.status = 0  # 软删除
    db.session.flush()

    # 从向量库移除
    sync_to_vector_store(doc.kb_id, [doc], action='delete')

    # 同时删除上传的文件（如果有）
    if doc.file_path:
        upload_dir = current_app.config.get('UPLOAD_FOLDER', 'uploads')
        file_path = os.path.join(upload_dir, doc.file_path)
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass

    db.session.commit()
    return jsonify({'code': 200, 'message': '删除成功'})


@document_bp.route('/batch-import', methods=['POST'])
@login_required
@admin_required
def batch_import():
    """批量导入文档（管理员）"""
    data = request.get_json()
    if not data or not data.get('documents') or not data.get('kb_id'):
        return jsonify({'code': 400, 'message': '请提供文档列表和知识库ID'}), 400

    kb_id = data['kb_id']
    docs_to_import = data['documents']
    created_docs = []

    for item in docs_to_import:
        if not item.get('title'):
            continue
        doc = Document(
            kb_id=kb_id,
            title=item['title'].strip(),
            content=item.get('content', ''),
            file_type=item.get('file_type', 'text'),
        )
        db.session.add(doc)
        db.session.flush()
        created_docs.append(doc)

    if created_docs:
        sync_to_vector_store(kb_id, created_docs, action='add')

    db.session.commit()
    return jsonify({
        'code': 200,
        'message': f'成功导入 {len(created_docs)} 篇文档',
        'data': [doc.to_dict() for doc in created_docs]
    })


@document_bp.route('/batch-upload', methods=['POST'])
@login_required
@admin_required
def batch_upload():
    """
    批量上传文档文件接口（管理员）
    支持一次上传多个文件，逐个解析后存入知识库
    """
    if 'files' not in request.files:
        return jsonify({'code': 400, 'message': '请选择要上传的文件'}), 400

    files = request.files.getlist('files')
    if not files or len(files) == 0:
        return jsonify({'code': 400, 'message': '文件列表为空'}), 400

    kb_id = request.form.get('kb_id', type=int)
    if not kb_id:
        return jsonify({'code': 400, 'message': '请指定所属知识库'}), 400

    success_count = 0
    fail_count = 0
    fail_messages = []
    created_docs = []

    upload_dir = current_app.config.get('UPLOAD_FOLDER', 'uploads')
    os.makedirs(upload_dir, exist_ok=True)

    for file in files:
        if not file or file.filename == '':
            continue

        try:
            # 检查文件类型
            if not allowed_file(file.filename):
                fail_count += 1
                fail_messages.append(f"{file.filename}: 不支持的文件格式")
                continue

            # 保存文件
            original_name = secure_filename(file.filename)
            ext = os.path.splitext(original_name)[1].lower()
            saved_name = f"{uuid.uuid4().hex}{ext}"
            save_path = os.path.join(upload_dir, saved_name)
            file.save(save_path)

            # 解析内容
            content, file_type = FileParser.parse(save_path)
            title = os.path.splitext(original_name)[0]

            doc = Document(
                kb_id=kb_id,
                title=title,
                content=content,
                file_type=file_type,
                file_path=saved_name,
            )
            db.session.add(doc)
            db.session.flush()
            created_docs.append(doc)
            success_count += 1

        except Exception as e:
            fail_count += 1
            fail_messages.append(f"{file.filename}: {str(e)}")

    # 批量同步到向量库
    if created_docs:
        sync_to_vector_store(kb_id, created_docs, action='add')

    db.session.commit()

    msg = f"上传完成：{success_count} 个成功"
    if fail_count > 0:
        msg += f"，{fail_count} 个失败"
        if fail_messages:
            msg += f"（{'; '.join(fail_messages[:3])}）"

    return jsonify({
        'code': 200,
        'message': msg,
        'data': {
            'success_count': success_count,
            'fail_count': fail_count,
            'items': [doc.to_dict() for doc in created_docs],
        }
    })