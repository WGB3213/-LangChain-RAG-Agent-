# -*- coding: utf-8 -*-
"""
SQLAlchemy 数据模型定义
映射 MySQL 数据库中 user、knowledge_base、document、qa_record 四张表
"""
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class User(db.Model):
    """用户模型 —— 对应 user 表，区分管理员和普通用户"""
    __tablename__ = 'user'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment='用户ID')
    username = db.Column(db.String(50), unique=True, nullable=False, comment='用户名')
    password = db.Column(db.String(64), nullable=False, comment='密码(MD5加密)')
    role = db.Column(db.String(10), nullable=False, default='user', comment='角色: admin-管理员, user-普通用户')
    nickname = db.Column(db.String(50), nullable=True, comment='昵称')
    email = db.Column(db.String(100), nullable=True, comment='邮箱')
    avatar = db.Column(db.String(255), nullable=True, comment='头像URL')
    status = db.Column(db.Integer, nullable=False, default=1, comment='状态: 1-启用, 0-禁用')
    create_time = db.Column(db.DateTime, nullable=False, default=datetime.now, comment='创建时间')
    update_time = db.Column(db.DateTime, nullable=False, default=datetime.now, onupdate=datetime.now, comment='更新时间')

    def to_dict(self):
        """将用户对象转为字典"""
        return {
            'id': self.id,
            'username': self.username,
            'role': self.role,
            'nickname': self.nickname,
            'email': self.email,
            'avatar': self.avatar,
            'status': self.status,
            'create_time': self.create_time.strftime('%Y-%m-%d %H:%M:%S') if self.create_time else None,
        }

    def __repr__(self):
        return f'<User {self.username}>'


class KnowledgeBase(db.Model):
    """知识库模型 —— 对应 knowledge_base 表"""
    __tablename__ = 'knowledge_base'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment='知识库ID')
    name = db.Column(db.String(100), nullable=False, comment='知识库名称')
    description = db.Column(db.Text, nullable=True, comment='知识库描述')
    icon = db.Column(db.String(255), nullable=True, comment='图标')
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, comment='创建者用户ID')
    status = db.Column(db.Integer, nullable=False, default=1, comment='状态: 1-启用, 0-禁用')
    create_time = db.Column(db.DateTime, nullable=False, default=datetime.now, comment='创建时间')
    update_time = db.Column(db.DateTime, nullable=False, default=datetime.now, onupdate=datetime.now, comment='更新时间')

    # 关联关系
    creator = db.relationship('User', backref='knowledge_bases', lazy=True)
    documents = db.relationship('Document', backref='knowledge_base', lazy='dynamic', cascade='all, delete-orphan')

    def to_dict(self):
        """将知识库对象转为字典"""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'icon': self.icon,
            'user_id': self.user_id,
            'creator_name': self.creator.nickname or self.creator.username if self.creator else None,
            'doc_count': self.documents.count() if self.documents else 0,
            'status': self.status,
            'create_time': self.create_time.strftime('%Y-%m-%d %H:%M:%S') if self.create_time else None,
            'update_time': self.update_time.strftime('%Y-%m-%d %H:%M:%S') if self.update_time else None,
        }

    def __repr__(self):
        return f'<KnowledgeBase {self.name}>'


class Document(db.Model):
    """文档模型 —— 对应 document 表"""
    __tablename__ = 'document'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment='文档ID')
    kb_id = db.Column(db.Integer, db.ForeignKey('knowledge_base.id', ondelete='CASCADE'), nullable=False, comment='所属知识库ID')
    title = db.Column(db.String(200), nullable=False, comment='文档标题')
    content = db.Column(db.Text, nullable=True, comment='文档正文内容')
    file_type = db.Column(db.String(20), nullable=False, default='text', comment='文件类型: text/pdf/docx/md')
    file_path = db.Column(db.String(500), nullable=True, comment='文件存储路径')
    status = db.Column(db.Integer, nullable=False, default=1, comment='状态: 1-正常, 0-删除')
    create_time = db.Column(db.DateTime, nullable=False, default=datetime.now, comment='创建时间')
    update_time = db.Column(db.DateTime, nullable=False, default=datetime.now, onupdate=datetime.now, comment='更新时间')

    def to_dict(self):
        """将文档对象转为字典"""
        return {
            'id': self.id,
            'kb_id': self.kb_id,
            'title': self.title,
            'content': self.content,
            'file_type': self.file_type,
            'file_path': self.file_path,
            'status': self.status,
            'create_time': self.create_time.strftime('%Y-%m-%d %H:%M:%S') if self.create_time else None,
            'update_time': self.update_time.strftime('%Y-%m-%d %H:%M:%S') if self.update_time else None,
        }

    def __repr__(self):
        return f'<Document {self.title}>'


class QARecord(db.Model):
    """问答记录模型 —— 对应 qa_record 表"""
    __tablename__ = 'qa_record'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment='记录ID')
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, comment='提问用户ID')
    kb_id = db.Column(db.Integer, db.ForeignKey('knowledge_base.id', ondelete='SET NULL'), nullable=True, comment='关联知识库ID')
    question = db.Column(db.Text, nullable=False, comment='用户问题')
    answer = db.Column(db.Text, nullable=True, comment='RAG回答内容')
    sources = db.Column(db.Text, nullable=True, comment='回答引用的文档来源(JSON格式)')
    feedback = db.Column(db.Integer, nullable=True, comment='用户反馈: 1-有用, 0-无用')
    create_time = db.Column(db.DateTime, nullable=False, default=datetime.now, comment='提问时间')

    # 关联关系
    user = db.relationship('User', backref='qa_records', lazy=True)

    def to_dict(self):
        """将问答记录对象转为字典"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'username': self.user.username if self.user else None,
            'kb_id': self.kb_id,
            'question': self.question,
            'answer': self.answer,
            'sources': self.sources,
            'feedback': self.feedback,
            'create_time': self.create_time.strftime('%Y-%m-%d %H:%M:%S') if self.create_time else None,
        }

    def __repr__(self):
        return f'<QARecord {self.id}>'
