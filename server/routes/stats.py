# -*- coding: utf-8 -*-
"""
数据统计模块 —— 管理后台首页的图表数据接口
"""
from datetime import datetime, timedelta
from flask import Blueprint, jsonify, current_app
from sqlalchemy import func
from models import db, User, KnowledgeBase, Document, QARecord
from routes.auth import login_required, admin_required

stats_bp = Blueprint('stats', __name__, url_prefix='/api/stats')


@stats_bp.route('/dashboard', methods=['GET'])
@login_required
@admin_required
def get_dashboard_stats():
    """
    获取管理后台首页统计数据
    包括：用户数、知识库数、文档数、问答数、以及趋势图数据
    """
    # 基础计数
    user_count = User.query.count()
    active_user_count = User.query.filter_by(status=1).count()
    kb_count = KnowledgeBase.query.count()
    doc_count = Document.query.filter_by(status=1).count()
    qa_count = QARecord.query.count()

    # 向量库统计
    vector_count = 0
    try:
        vector_count = current_app.embedding_service.get_collection_stats().get('count', 0)
    except Exception:
        pass

    # 近7天每日问答数量趋势
    seven_days_ago = datetime.now() - timedelta(days=7)
    daily_qa = db.session.query(
        func.date(QARecord.create_time).label('date'),
        func.count(QARecord.id).label('count')
    ).filter(
        QARecord.create_time >= seven_days_ago
    ).group_by(
        func.date(QARecord.create_time)
    ).order_by(
        func.date(QARecord.create_time)
    ).all()

    # 填充7天数据（无数据的天填0）
    date_map = {r[0]: r[1] for r in daily_qa}
    qa_trend = []
    for i in range(6, -1, -1):
        day = (datetime.now() - timedelta(days=i)).strftime('%m-%d')
        date_obj = (datetime.now() - timedelta(days=i)).date()
        qa_trend.append({
            'date': day,
            'count': date_map.get(date_obj, 0),
        })

    # 各知识库的文档数量分布
    kb_doc_stats = db.session.query(
        KnowledgeBase.name,
        func.count(Document.id).label('count')
    ).outerjoin(
        Document, Document.kb_id == KnowledgeBase.id
    ).filter(
        Document.status == 1
    ).group_by(
        KnowledgeBase.id, KnowledgeBase.name
    ).all()

    kb_doc_distribution = [
        {'name': r[0], 'count': r[1]} for r in kb_doc_stats
    ]

    # 问答反馈统计
    positive_feedback = QARecord.query.filter_by(feedback=1).count()
    negative_feedback = QARecord.query.filter_by(feedback=0).count()

    # 各角色用户比例
    admin_count = User.query.filter_by(role='admin').count()
    regular_user_count = User.query.filter_by(role='user').count()

    return jsonify({
        'code': 200,
        'data': {
            'summary': {
                'user_count': user_count,
                'active_user_count': active_user_count,
                'kb_count': kb_count,
                'doc_count': doc_count,
                'qa_count': qa_count,
                'vector_count': vector_count,
            },
            'qa_trend': qa_trend,
            'kb_doc_distribution': kb_doc_distribution,
            'feedback_stats': {
                'positive': positive_feedback,
                'negative': negative_feedback,
                'total': positive_feedback + negative_feedback,
            },
            'user_role_stats': {
                'admin': admin_count,
                'user': regular_user_count,
            }
        }
    })


@stats_bp.route('/users', methods=['GET'])
@login_required
@admin_required
def list_users():
    """获取用户列表（管理员后台用户管理）"""
    from flask import request

    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    query = User.query.order_by(User.create_time.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'code': 200,
        'data': {
            'items': [u.to_dict() for u in pagination.items],
            'total': pagination.total,
            'page': pagination.page,
            'per_page': pagination.per_page,
            'pages': pagination.pages,
        }
    })


@stats_bp.route('/users/<int:user_id>/status', methods=['PUT'])
@login_required
@admin_required
def toggle_user_status(user_id):
    """启用/禁用用户账号（管理员）"""
    user = User.query.get(user_id)
    if not user:
        return {'code': 404, 'message': '用户不存在'}, 404

    if user.role == 'admin':
        return {'code': 400, 'message': '不能禁用管理员账号'}, 400

    user.status = 0 if user.status == 1 else 1
    db.session.commit()

    return jsonify({
        'code': 200,
        'message': '操作成功',
        'data': {'status': user.status}
    })


@stats_bp.route('/users/<int:user_id>', methods=['DELETE'])
@login_required
@admin_required
def delete_user(user_id):
    """删除用户（管理员）"""
    user = User.query.get(user_id)
    if not user:
        return {'code': 404, 'message': '用户不存在'}, 404

    if user.role == 'admin':
        return {'code': 400, 'message': '不能删除管理员账号'}, 400

    db.session.delete(user)
    db.session.commit()
    return jsonify({'code': 200, 'message': '删除成功'})
