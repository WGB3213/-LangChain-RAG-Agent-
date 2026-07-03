from flask import Flask
from flask_cors import CORS
from config import Config
from models import db
from services.embedding_service import EmbeddingService
from services.rag_service import RAGService


# ---- 创建 Flask 应用 ----
app = Flask(__name__)
app.config.from_object(Config)

# ---- 允许跨域请求（前后端分离开发） ----
CORS(app)

# ---- 初始化数据库 ----
db.init_app(app)

# ---- 初始化RAG和嵌入向量服务 ----
embedding_service = EmbeddingService(app)
rag_service = RAGService(app)

# 将服务实例挂载到 app 上，供路由模块通过 current_app 访问
app.embedding_service = embedding_service
app.rag_service = rag_service

# ---- 注册蓝图（路由模块） ----
from routes.auth import auth_bp
from routes.knowledge import knowledge_bp
from routes.document import document_bp
from routes.qa import qa_bp
from routes.stats import stats_bp

app.register_blueprint(auth_bp)
app.register_blueprint(knowledge_bp)
app.register_blueprint(document_bp)
app.register_blueprint(qa_bp)
app.register_blueprint(stats_bp)


@app.route('/api/health')
def health_check():
    """健康检查接口"""
    return {'code': 200, 'message': 'OK', 'data': {'status': 'running'}}


# ---- 数据库初始化命令 ----
@app.cli.command('init-db')
def init_db_command():
    """初始化数据库表结构"""
    with app.app_context():
        db.create_all()
    print('数据库表创建完成!')


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
