#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据采集管理模块测试脚本
"""

import requests
import json
import time

# 基础配置
BASE_URL = 'http://127.0.0.1:5000'
USERNAME = 'admin'
PASSWORD = 'admin123'

# 登录获取会话
def login():
    """登录系统获取会话"""
    print("=== 登录系统 ===")
    
    try:
        # 创建会话对象
        session = requests.Session()
        
        # 先获取登录页面，提取CSRF令牌
        login_page = session.get(f'{BASE_URL}/login')
        
        # 从响应中提取CSRF令牌（查找name="csrf_token"的input元素）
        import re
        csrf_token = re.search(r'name="csrf_token" type="hidden" value="([^"]+)"', login_page.text)
        if not csrf_token:
            print("未找到CSRF令牌！")
            # 尝试不使用CSRF令牌登录
            return _login_without_csrf(session)
        
        csrf_token_value = csrf_token.group(1)
        print(f"获取到CSRF令牌: {csrf_token_value[:10]}...")
        
        # 登录请求
        login_data = {
            'csrf_token': csrf_token_value,
            'username': USERNAME,
            'password': PASSWORD,
            'submit': '登录'
        }
        
        response = session.post(f'{BASE_URL}/login', data=login_data, allow_redirects=True)
        
        print(f"登录请求状态码: {response.status_code}")
        print(f"登录后URL: {response.url}")
        
        # 检查是否登录成功 - 通过URL判断
        if response.url == f'{BASE_URL}/' or '/index' in response.url:
            print("登录成功！")
            return session
        else:
            print("使用CSRF令牌登录失败！")
            # 尝试不使用CSRF令牌登录
            return _login_without_csrf(session)
            
    except Exception as e:
        print(f"登录失败: {str(e)}")
        return None

# 不使用CSRF令牌登录
def _login_without_csrf(session):
    """不使用CSRF令牌尝试登录"""
    print("尝试不使用CSRF令牌登录...")
    
    try:
        login_data = {
            'username': USERNAME,
            'password': PASSWORD,
            'submit': '登录'
        }
        
        response = session.post(f'{BASE_URL}/login', data=login_data, allow_redirects=True)
        
        print(f"登录请求状态码: {response.status_code}")
        print(f"登录后URL: {response.url}")
        
        # 检查是否登录成功 - 通过URL判断
        if response.url == f'{BASE_URL}/' or '/index' in response.url:
            print("不使用CSRF令牌登录成功！")
            return session
        else:
            print("不使用CSRF令牌登录失败！")
            print(f"响应内容: {response.text[:300]}...")  # 打印部分响应内容用于调试
            return None
            
    except Exception as e:
        print(f"不使用CSRF令牌登录失败: {str(e)}")
        return None

# 测试数据采集功能
def test_data_collection(session):
    """测试数据采集功能"""
    print("=== 测试数据采集功能 ===")
    
    # 测试参数
    test_params = {
        'keyword': '测试新闻',
        'num': 10,
        'pages': 1
    }
    
    try:
        # 调用数据采集API
        response = session.post(f'{BASE_URL}/api/crawler', 
                               headers={'Content-Type': 'application/json'},
                               data=json.dumps(test_params))
        
        if response.status_code == 200:
            result = response.json()
            print(f"采集结果: {'成功' if result.get('success') else '失败'}")
            print(f"采集到 {result.get('count', 0)} 条数据")
            
            if result.get('results'):
                print("\n部分采集结果示例:")
                for i, item in enumerate(result['results'][:3], 1):
                    print(f"{i}. 标题: {item.get('title')}")
                    print(f"   来源: {item.get('source')}")
                    print(f"   URL: {item.get('original_url')}")
                    print()
            
            return result
        else:
            print(f"请求失败，状态码: {response.status_code}")
            print(f"响应内容: {response.text}")
            return None
            
    except Exception as e:
        print(f"采集测试失败: {str(e)}")
        return None

# 测试深度采集功能

def test_deep_crawl(session):
    """测试深度采集功能"""
    print("\n=== 测试深度采集功能 ===")
    
    # 使用一个可靠的测试URL（百度首页）来验证深度采集功能
    url = 'https://www.baidu.com'
    
    try:
        # 调用深度采集API
        print(f"正在深度采集URL: {url}")
        response = session.post(f'{BASE_URL}/deep_crawl', 
                               headers={'Content-Type': 'application/json'},
                               data=json.dumps({'url': url}))
        
        print(f"深度采集响应状态码: {response.status_code}")
        print(f"深度采集响应内容: {response.text}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"深度采集结果: {'成功' if result.get('success') else '失败'}")
            
            if result.get('data'):
                data = result['data']
                print(f"标题: {data.get('title')}")
                print(f"URL: {data.get('url')}")
                print(f"正文长度: {len(data.get('content', ''))} 字符")
                print(f"图片数量: {len(data.get('images', []))}")
            
            return result
        else:
            print(f"请求失败，状态码: {response.status_code}")
            print(f"响应内容: {response.text}")
            return None
            
    except Exception as e:
        print(f"深度采集测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

# 测试数据保存功能
def test_data_save(session, data_list):
    """测试数据保存功能"""
    print("\n=== 测试数据保存功能 ===")
    
    try:
        # 调用数据保存API
        response = session.post(f'{BASE_URL}/save_crawl_data', 
                               headers={'Content-Type': 'application/json'},
                               data=json.dumps({'data': data_list[:2]}))
        
        if response.status_code == 200:
            result = response.json()
            print(f"保存结果: {'成功' if result.get('success') else '失败'}")
            print(f"成功保存 {result.get('saved_count', 0)} 条数据")
            return result
        else:
            print(f"请求失败，状态码: {response.status_code}")
            print(f"响应内容: {response.text}")
            return None
            
    except Exception as e:
        print(f"数据保存测试失败: {str(e)}")
        return None

# 主测试函数
def main():
    """主测试函数"""
    print("开始测试数据采集管理模块...")
    
    # 登录获取会话
    session = login()
    
    if session:
        # 测试数据采集
        collection_result = test_data_collection(session)
        
        # 测试深度采集
        deep_result = test_deep_crawl(session)
        
        # 更新第一条数据的深度采集状态（如果有采集结果）
        if collection_result and collection_result.get('results') and deep_result and deep_result.get('success'):
            first_item = collection_result['results'][0]
            first_item['is_deep_crawled'] = True
            first_item['deep_crawl_status'] = 'completed'
            first_item['content'] = deep_result.get('data', {}).get('content', '')
            
            # 测试数据保存
            test_data_save(session, collection_result['results'])
    
    print("\n所有测试完成！")

if __name__ == '__main__':
    main()
