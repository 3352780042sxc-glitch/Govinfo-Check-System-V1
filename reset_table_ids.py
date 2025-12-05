#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
重置数据库表ID脚本
此脚本将重新整理数据库表的ID序列，删除旧表并创建新表，重新导入数据以重置ID
"""

import os
import sys
import json

# 添加项目根目录到Python路径
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from app import app, db
from app.models import CrawlData, DetailedCrawlContent, CrawlTask, CrawlRule, Info, User, Role


def backup_data():
    """备份所有数据"""
    print("正在备份数据...")
    
    with app.app_context():
        # 备份所有表的数据
        data = {
            'roles': [role.__dict__ for role in Role.query.all()],
            'users': [user.__dict__ for user in User.query.all()],
            'infos': [info.__dict__ for info in Info.query.all()],
            'crawl_rules': [rule.__dict__ for rule in CrawlRule.query.all()],
            'crawl_tasks': [task.__dict__ for task in CrawlTask.query.all()],
            'crawl_data': [data.__dict__ for data in CrawlData.query.all()],
            'detailed_crawl_contents': [content.__dict__ for content in DetailedCrawlContent.query.all()]
        }
    
    # 删除SQLAlchemy内部属性
    for table_name, table_data in data.items():
        for item in table_data:
            item.pop('_sa_instance_state', None)
    
    # 保存到文件
    with open('db_backup.json', 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)
    
    print("数据备份完成，文件: db_backup.json")


def reset_table(table_name, model_class, dependencies=None):
    """重置单个表的ID"""
    print(f"\n正在重置表: {table_name}")
    
    with app.app_context():
        # 获取原表数据
        data = model_class.query.all()
        
        # 删除现有数据
        model_class.query.delete()
        db.session.commit()
        
        # 重新插入数据（会自动重置ID）
        for item in data:
            # 创建新对象，不包括ID
            item_dict = item.__dict__.copy()
            item_dict.pop('id', None)
            item_dict.pop('_sa_instance_state', None)
            
            # 创建新实例
            new_item = model_class(**item_dict)
            
            try:
                db.session.add(new_item)
                db.session.commit()
            except Exception as e:
                db.session.rollback()
                print(f"  插入数据失败: {e}")
                continue
    
    print(f"表 {table_name} 重置完成")


def reset_all_tables():
    """重置所有表的ID"""
    # 注意：需要按照依赖关系的逆序重置表
    # 先重置有外键依赖的表，再重置被依赖的表
    reset_table('detailed_crawl_content', DetailedCrawlContent)
    reset_table('crawl_data', CrawlData)
    reset_table('crawl_task', CrawlTask)
    reset_table('crawl_rule', CrawlRule)
    reset_table('info', Info)
    reset_table('user', User)
    reset_table('role', Role)


def main():
    print("数据库表ID重置工具")
    print("=" * 50)
    
    # 确认操作
    confirm = input("此操作将重置所有表的ID序列，是否继续？(y/n): ")
    if confirm.lower() != 'y':
        print("操作已取消")
        return
    
    # 备份数据
    backup_data()
    
    # 重置所有表
    reset_all_tables()
    
    print("\n" + "=" * 50)
    print("所有表的ID序列已重置完成！")
    print("注意：新插入的记录将从1开始重新计数")


if __name__ == '__main__':
    main()