# -*- coding: utf-8 -*-
"""
认证模块 —— 用户登录、注册、信息查询
"""
import hashlib
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify, current_app
import jwt
from functools import wraps
from models import db, User


auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')


def md5_encrypt(password):
    """MD5加密工具函数"""
    return hashlib.md5(password.encode('utf-8')).hexdigest()


def generate_token(user_id, role, expire_hours=24):
    """生成JWT令牌"""
    payload = {
        'user_id': user_id,
        'role': role,
        'exp': datetime.utcnow() + timedelta(hours=expire_hours),
        'iat': datetime.utcnow(),
    }
    return jwt.encode(payload, current_app.config['SECRET_KEY'], algorithm='HS256')


def login_required(f):
    """登录认证装饰器 —— 验证JWT令牌"""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if not token:
            return jsonify({'code': 401, 'message': '未登录，请先登录'}), 401
        try:
            payload = jwt.decode(token, current_app.config['SECRET_KEY'], algorithms=['HS256'])
            request.current_user_id = payload['user_id']
            request.current_role = payload['role']
        except jwt.ExpiredSignatureError:
            return jsonify({'code': 401, 'message': '登录已过期，请重新登录'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'code': 401, 'message': '无效的令牌'}), 401
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    """管理员权限装饰器"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if getattr(request, 'current_role', None) != 'admin':
            return jsonify({'code': 403, 'message': '权限不足，仅管理员可操作'}), 403
        return f(*args, **kwargs)
    return decorated


@auth_bp.route('/login', methods=['POST'])
def login():
    """用户登录接口"""
    data = request.get_json()
    if not data or not data.get('username') or not data.get('password'):
        return jsonify({'code': 400, 'message': '请提供用户名和密码'}), 400

    username = data['username'].strip()
    password = md5_encrypt(data['password'].strip())

    user = User.query.filter_by(username=username).first()
    if not user or user.password != password:
        return jsonify({'code': 401, 'message': '用户名或密码错误'}), 401

    if user.status != 1:
        return jsonify({'code': 403, 'message': '账号已被禁用'}), 403

    token = generate_token(user.id, user.role)
    return jsonify({
        'code': 200,
        'message': '登录成功',
        'data': {
            'token': token,
            'user': user.to_dict(),
        }
    })


@auth_bp.route('/register', methods=['POST'])
def register():
    """用户注册接口"""
    data = request.get_json()
    if not data or not data.get('username') or not data.get('password'):
        return jsonify({'code': 400, 'message': '请提供用户名和密码'}), 400

    username = data['username'].strip()
    password = md5_encrypt(data['password'].strip())

    # 检查用户名是否已存在
    if User.query.filter_by(username=username).first():
        return jsonify({'code': 400, 'message': '用户名已存在'}), 400

    # 创建新用户，默认角色为普通用户
    user = User(
        username=username,
        password=password,
        role='user',
        nickname=data.get('nickname', username),
        email=data.get('email', ''),
    )
    db.session.add(user)
    db.session.commit()

    token = generate_token(user.id, user.role)
    return jsonify({
        'code': 200,
        'message': '注册成功',
        'data': {
            'token': token,
            'user': user.to_dict(),
        }
    })


@auth_bp.route('/profile', methods=['GET'])
@login_required
def get_profile():
    """获取当前用户信息"""
    user = User.query.get(request.current_user_id)
    if not user:
        return jsonify({'code': 404, 'message': '用户不存在'}), 404
    return jsonify({'code': 200, 'data': user.to_dict()})


@auth_bp.route('/profile', methods=['PUT'])
@login_required
def update_profile():
    """更新当前用户信息"""
    user = User.query.get(request.current_user_id)
    if not user:
        return jsonify({'code': 404, 'message': '用户不存在'}), 404

    data = request.get_json()
    if data.get('nickname'):
        user.nickname = data['nickname']
    if data.get('email'):
        user.email = data['email']

    db.session.commit()
    return jsonify({'code': 200, 'message': '更新成功', 'data': user.to_dict()})


@auth_bp.route('/change-password', methods=['PUT'])
@login_required
def change_password():
    """修改密码"""
    user = User.query.get(request.current_user_id)
    if not user:
        return jsonify({'code': 404, 'message': '用户不存在'}), 404

    data = request.get_json()
    old_pwd = md5_encrypt(data.get('old_password', ''))
    if user.password != old_pwd:
        return jsonify({'code': 400, 'message': '原密码错误'}), 400

    user.password = md5_encrypt(data.get('new_password', ''))
    db.session.commit()
    return jsonify({'code': 200, 'message': '密码修改成功'})
