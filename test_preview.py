from app import app, db
from app.models import CrawlData, DetailedCrawlContent

with app.app_context():
    # 查看表中数据数量
    print('CrawlData表行数:', CrawlData.query.count())
    print('DetailedCrawlContent表行数:', DetailedCrawlContent.query.count())
    
    # 查看是否有已深度采集的数据
    deep_crawled_data = CrawlData.query.filter_by(is_deep_crawled=True).all()
    print(f'已深度采集的数据数量: {len(deep_crawled_data)}')
    
    # 如果有数据，查看第一个的详细内容
    if deep_crawled_data:
        first_item = deep_crawled_data[0]
        print(f'\n第一个深度采集数据:')
        print(f'ID: {first_item.id}')
        print(f'Title: {first_item.title}')
        print(f'Is deep crawled: {first_item.is_deep_crawled}')
        print(f'Deep crawl status: {first_item.deep_crawl_status}')
        
        if first_item.detailed_content:
            print(f'Detailed content exists: True')
            print(f'Detailed content title: {first_item.detailed_content.title}')
            print(f'Detailed content length: {len(first_item.detailed_content.content)} characters')
        else:
            print(f'Detailed content exists: False')
    
    # 查看是否有详细内容记录
    if DetailedCrawlContent.query.count() > 0:
        first_detailed = DetailedCrawlContent.query.first()
        print(f'\n第一个详细内容记录:')
        print(f'ID: {first_detailed.id}')
        print(f'Title: {first_detailed.title}')
        print(f'CrawlData ID: {first_detailed.crawl_data_id}')
        print(f'Content length: {len(first_detailed.content)} characters')
