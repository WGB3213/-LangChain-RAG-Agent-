# -*- coding: utf-8 -*-
"""
知识库管理模块 —— 知识库的增删改查
"""
from flask import Blueprint, request, jsonify
from models import db, KnowledgeBase, Document
from routes.auth import login_required, admin_required

knowledge_bp = Blueprint('knowledge', __name__, url_prefix='/api/knowledge')


@knowledge_bp.route('', methods=['GET'])
@login_required
def list_knowledge_bases():
    """获取知识库列表 —— 管理员看全部，普通用户只看启用的"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    keyword = request.args.get('keyword', '', type=str).strip()

    query = KnowledgeBase.query

    # 普通用户只能看到启用的知识库
    if request.current_role != 'admin':
        query = query.filter(KnowledgeBase.status == 1)

    if keyword:
        query = query.filter(KnowledgeBase.name.like(f'%{keyword}%'))

    # 按创建时间降序排列
    query = query.order_by(KnowledgeBase.create_time.desc())

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    items = [kb.to_dict() for kb in pagination.items]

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


@knowledge_bp.route('/<int:kb_id>', methods=['GET'])
@login_required
def get_knowledge_base(kb_id):
    """获取单个知识库详情"""
    kb = KnowledgeBase.query.get(kb_id)
    if not kb:
        return jsonify({'code': 404, 'message': '知识库不存在'}), 404
    return jsonify({'code': 200, 'data': kb.to_dict()})


@knowledge_bp.route('', methods=['POST'])
@login_required
@admin_required
def create_knowledge_base():
    """创建知识库（管理员）"""
    data = request.get_json()
    if not data or not data.get('name'):
        return jsonify({'code': 400, 'message': '请输入知识库名称'}), 400

    kb = KnowledgeBase(
        name=data['name'].strip(),
        description=data.get('description', ''),
        icon=data.get('icon', ''),
        user_id=request.current_user_id,
    )
    db.session.add(kb)
    db.session.commit()

    return jsonify({'code': 200, 'message': '创建成功', 'data': kb.to_dict()})


@knowledge_bp.route('/<int:kb_id>', methods=['PUT'])
@login_required
@admin_required
def update_knowledge_base(kb_id):
    """更新知识库（管理员）"""
    kb = KnowledgeBase.query.get(kb_id)
    if not kb:
        return jsonify({'code': 404, 'message': '知识库不存在'}), 404

    data = request.get_json()
    if data.get('name'):
        kb.name = data['name'].strip()
    if 'description' in data:
        kb.description = data['description']
    if 'icon' in data:
        kb.icon = data['icon']
    if 'status' in data:
        kb.status = data['status']

    db.session.commit()
    return jsonify({'code': 200, 'message': '更新成功', 'data': kb.to_dict()})


@knowledge_bp.route('/<int:kb_id>', methods=['DELETE'])
@login_required
@admin_required
def delete_knowledge_base(kb_id):
    """删除知识库（管理员）"""
    kb = KnowledgeBase.query.get(kb_id)
    if not kb:
        return jsonify({'code': 404, 'message': '知识库不存在'}), 404

    db.session.delete(kb)
    db.session.commit()

    return jsonify({'code': 200, 'message': '删除成功'})


@knowledge_bp.route('/all', methods=['GET'])
@login_required
def get_all_knowledge_bases():
    """获取所有启用的知识库（简易列表，用于前端下拉选择）"""
    query = KnowledgeBase.query.filter_by(status=1)
    if request.current_role != 'admin':
        query = query.filter(KnowledgeBase.status == 1)

    kbs = query.order_by(KnowledgeBase.create_time.desc()).all()
    return jsonify({
        'code': 200,
        'data': [{'id': kb.id, 'name': kb.name, 'doc_count': kb.documents.count()} for kb in kbs]
    })
