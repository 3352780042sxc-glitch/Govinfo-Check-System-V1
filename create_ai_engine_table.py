from app import app, db
from app.models import AIEngine

# 创建应用上下文
with app.app_context():
    # 创建表
    db.create_all()
    print("AIEngine表创建成功！")
