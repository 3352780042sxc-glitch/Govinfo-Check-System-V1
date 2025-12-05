import requests
import json
from bs4 import BeautifulSoup

# 测试批量删除功能

def test_batch_delete():
    # 测试URL
    base_url = 'http://localhost:5000'
    login_url = f'{base_url}/login'
    batch_delete_url = f'{base_url}/warehouse/batch_delete'
    
    # 创建会话
    session = requests.Session()
    
    try:
        # 获取登录页面，提取csrf_token
        login_page = session.get(login_url)
        soup = BeautifulSoup(login_page.text, 'html.parser')
        
        # 查找csrf_token
        csrf_token = soup.find('input', {'name': 'csrf_token'})
        if not csrf_token:
            print('未找到csrf_token')
            return None
        
        csrf_token_value = csrf_token.get('value')
        print(f'获取到csrf_token: {csrf_token_value}')
        
        # 登录信息
        login_data = {
            'username': 'admin',  # 假设默认管理员用户名是admin
            'password': 'admin123',  # 假设默认管理员密码是password
            'csrf_token': csrf_token_value
        }
        
        # 登录获取会话
        login_response = session.post(login_url, data=login_data, allow_redirects=False)
        print(f'登录状态码: {login_response.status_code}')
        
        # 如果登录成功
        if login_response.status_code == 302:
            # 获取当前存在的数据ID列表
            warehouse_url = f'{base_url}/warehouse'
            warehouse_response = session.get(warehouse_url)
            
            # 解析HTML获取所有数据ID
            soup = BeautifulSoup(warehouse_response.text, 'html.parser')
            checkboxes = soup.find_all('input', {'name': 'checked'})
            
            # 提取ID列表
            all_ids = [checkbox.get('value') for checkbox in checkboxes]
            print(f'找到{len(all_ids)}条数据，ID列表: {all_ids}')
            
            if not all_ids:
                print('数据库中没有数据可供测试删除')
                return None
            
            # 选择前2个ID进行测试删除
            test_ids = all_ids[:2]
            print(f'选择测试删除的ID: {test_ids}')
            
            # 获取批量删除请求所需的csrf_token（可能与登录不同）
            batch_delete_csrf_token = session.cookies.get('csrf_token')
            
            # 测试批量删除
            delete_response = session.post(
                batch_delete_url,
                json={'ids': test_ids},
                headers={
                    'Content-Type': 'application/json',
                    'X-CSRFToken': batch_delete_csrf_token
                }
            )
            
            print(f'批量删除响应状态码: {delete_response.status_code}')
            print(f'批量删除响应内容: {delete_response.text}')
            
            if delete_response.status_code == 200:
                result = delete_response.json()
                print(f'批量删除结果: {result}')
                return result
            else:
                print('批量删除请求失败')
                return None
        else:
            print('登录失败')
            return None
            
    except Exception as e:
        print(f'测试过程中出现错误: {str(e)}')
        return None

if __name__ == '__main__':
    print('开始测试批量删除功能...')
    test_batch_delete()