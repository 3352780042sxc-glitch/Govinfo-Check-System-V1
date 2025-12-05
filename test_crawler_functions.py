import sys
import os

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.crawler import baidu_news_crawler, xinhua_news_crawler

def test_crawler_functions():
    """测试爬虫函数的调用是否正常"""
    print("开始测试爬虫函数...")
    
    # 测试参数
    keyword = "四川"
    pages = 1
    quantity = 5
    
    # 测试进度回调函数
    def progress_callback(progress_data):
        print(f"进度更新: {progress_data}")
    
    try:
        # 测试百度新闻爬虫
        print(f"\n测试百度新闻爬虫 (关键词: {keyword}, 页数: {pages}, 数量: {quantity})...")
        baidu_results = baidu_news_crawler(keyword=keyword, pages=pages, quantity=quantity, progress_callback=progress_callback)
        print(f"百度新闻爬虫结果: {len(baidu_results)} 条新闻")
        for i, news in enumerate(baidu_results[:3], 1):
            print(f"  第{i}条: {news['title']}")
        
        # 测试新华网爬虫
        print(f"\n测试新华网四川频道爬虫 (关键词: {keyword}, 页数: {pages}, 数量: {quantity})...")
        xinhua_results = xinhua_news_crawler(keyword=keyword, pages=pages, quantity=quantity, progress_callback=progress_callback)
        print(f"新华网爬虫结果: {len(xinhua_results)} 条新闻")
        for i, news in enumerate(xinhua_results[:3], 1):
            print(f"  第{i}条: {news['title']}")
        
        print("\n所有爬虫函数测试成功！")
        return True
    except Exception as e:
        print(f"\n测试失败: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_crawler_functions()