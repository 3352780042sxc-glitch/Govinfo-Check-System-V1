import requests
from bs4 import BeautifulSoup
from urllib.parse import quote
import time
import random

# 存储全局进度状态
global_progress = {}

# 新华网搜索爬虫（使用四川频道，支持关键词过滤）
def xinhua_news_crawler(keyword, pages=1, quantity=20, progress_callback=None):
    # 处理空关键词
    keyword = keyword.strip() if keyword else ""
    # 设置请求头（更完整的请求头，模拟真实浏览器）
    headers_list = [
        {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Cache-Control": "max-age=0"
        },
        {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Firefox/135.0",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Cache-Control": "max-age=0"
        }
    ]
    
    # 提取新闻信息
    news_results = []
    base_url = 'http://sc.news.cn'
    
    try:
        # 循环爬取多页
        for page in range(pages):
            # 计算页面进度
            page_progress = ((page + 1) / pages) * 100
            total_progress = ((page + 1) / (pages * 2)) * 100  # 分配一半的进度给页面爬取
            
            # 更新进度
            if progress_callback:
                progress_callback({
                    'total_progress': int(total_progress),
                    'page_progress': int(page_progress),
                    'current_page': page + 1,
                    'message': f'正在采集新华网四川频道关于"{keyword}"的新闻...'
                })
            
            # 构造URL（新华网四川频道，预留分页）
            url = f"{base_url}/scyw.htm"
            
            # 随机选择一个用户代理
            headers = random.choice(headers_list)
            
            # 发送请求，增加超时时间
            response = requests.get(url, headers=headers, timeout=20)
            response.raise_for_status()
            
            # 解析HTML
            soup = BeautifulSoup(response.text, 'lxml')
            
            # 查找新闻结果项（四川频道的结构）
            news_items = []
            # 查找包含新闻的主要容器（根据四川频道页面结构）
            main_container = soup.find(class_='section_list') or soup.find(class_='newscenter_list')
            
            if main_container:
                # 查找所有新闻链接
                news_links = main_container.find_all('a')
                news_items = [link for link in news_links if link.find('dt')]  # 只保留包含dt标签的链接
            
            # 如果没有找到结果，尝试另一种选择器
            if not news_items:
                # 查找所有dt标签的父链接
                dt_tags = soup.find_all('dt')
                news_items = []
                for dt in dt_tags:
                    parent_link = dt.find_parent('a')
                    if parent_link:
                        news_items.append(parent_link)
            
            # 如果还是没有找到结果，退出循环
            if not news_items:
                print("没有找到新闻结果")
                break
            
            for idx, link in enumerate(news_items):
                # 计算详细进度
                item_progress = ((idx + 1) / len(news_items)) * 50 / pages + total_progress
                
                # 更新进度
                if progress_callback:
                    progress_callback({
                        'total_progress': int(item_progress),
                        'page_progress': int(page_progress),
                        'current_page': page + 1,
                        'message': f'正在解析第{idx + 1}条新闻...'
                    })
                
                # 提取标题
                dt = link.find('dt')
                if not dt:
                    continue
                title = dt.text.strip()
                
                # 关键词过滤：只保留包含关键词的新闻
                if keyword.lower() not in title.lower():
                    continue
                
                # 提取链接
                original_url = link.get('href')
                if not original_url:
                    continue
                
                # 处理相对路径
                if not original_url.startswith('http'):
                    if original_url.startswith('/'):
                        original_url = f"{base_url}{original_url}"
                    else:
                        original_url = f"{base_url}/{original_url}"
                
                # 提取封面图片
                cover = ""
                img = link.find('img')
                if img and 'src' in img.attrs:
                    cover = img['src']
                    # 处理相对路径
                    if not cover.startswith('http'):
                        if cover.startswith('/'):
                            cover = f"{base_url}{cover}"
                        else:
                            cover = f"{base_url}/{cover}"
                
                # 提取时间
                source = "新华网四川频道"
                span = link.find('span')
                if span:
                    time_str = span.text.strip()
                    if time_str:
                        source += f" {time_str}"
                
                # 添加到结果列表
                news_results.append({
                    'title': title,
                    'cover': cover,
                    'original_url': original_url,
                    'source': source
                })
            
            # 随机延迟1-3秒，避免被反爬
            time.sleep(random.uniform(1, 3))
    
        # 更新进度为100%
        if progress_callback:
            progress_callback({
                'total_progress': 100,
                'page_progress': 100,
                'current_page': pages,
                'message': '采集完成！'
            })
        
        # 去重：根据标题和链接去重
        unique_results = []
        seen = set()
        for news in news_results:
            # 创建唯一标识
            key = (news['title'], news['original_url'])
            if key not in seen:
                seen.add(key)
                unique_results.append(news)
                # 如果达到指定数量，停止添加
                if len(unique_results) >= quantity:
                    break
        
        return unique_results
        
    except requests.RequestException as e:
        print(f"请求错误: {e}")
        return []
    except Exception as e:
        print(f"解析错误: {e}")
        return []

# 百度新闻搜索爬虫
def baidu_news_crawler(keyword, pages=3, quantity=30, progress_callback=None):
    # 处理空关键词
    keyword = keyword.strip() if keyword else ""
    
    # 编码关键字
    encoded_keyword = quote(keyword)
    
    # 设置请求头
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36 Edg/142.0.0.0",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6",
        "Cache-Control": "max-age=0",
        "Connection": "keep-alive",
        "Host": "www.baidu.com",
        "Upgrade-Insecure-Requests": "1"
    }
    
    # 提取新闻信息
    news_results = []
    
    try:
        # 循环爬取多页
        for page in range(pages):
            # 计算页面进度
            page_progress = ((page + 1) / pages) * 100
            total_progress = ((page + 1) / (pages * 2)) * 100  # 分配一半的进度给页面爬取
            
            # 更新进度
            if progress_callback:
                progress_callback({
                    'total_progress': int(total_progress),
                    'page_progress': int(page_progress),
                    'current_page': page + 1,
                    'message': f'正在采集第{page + 1}页数据...'
                })
            
            # 构造百度新闻搜索URL，包含分页参数
            pn = page * 10  # 百度搜索每页10条结果，pn参数表示起始位置
            url = f"https://www.baidu.com/s?wd={encoded_keyword}&rsv_spt=1&rsv_iqid=0xc9bcdfe301ed3bff&issp=1&f=8&rsv_bp=1&rsv_idx=2&ie=utf-8&tn=baiduhome_pg&rsv_enter=1&rsv_dl=tb&rsv_sug3=6&rsv_sug1=4&rsv_sug7=100&rsv_btype=i&prefixsug={encoded_keyword}&rsp=0&rsv_sug4=3575&pn={pn}"
            
            # 发送请求
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            # 解析HTML
            soup = BeautifulSoup(response.text, 'lxml')
            
            # 百度新闻搜索结果通常在class为"result"的div中
            result_divs = soup.find_all('div', class_='result')
            
            # 如果没有找到结果，可能是被反爬了，退出循环
            if not result_divs:
                print(f"第{page+1}页没有找到结果，可能被反爬了")
                break
            
            for idx, div in enumerate(result_divs):
                # 计算详细进度
                item_progress = ((idx + 1) / len(result_divs)) * 50 / pages + total_progress
                
                # 更新进度
                if progress_callback:
                    progress_callback({
                        'total_progress': int(item_progress),
                        'page_progress': int(page_progress),
                        'current_page': page + 1,
                        'message': f'正在解析第{page + 1}页第{idx + 1}条新闻...'
                    })
                
                # 提取标题
                title_elem = div.find('h3')
                if title_elem:
                    title = title_elem.text.strip()
                    
                    # 提取链接
                    link_elem = title_elem.find('a')
                    if link_elem and 'href' in link_elem.attrs:
                        link = link_elem['href']
                        
                        # 不再抓取摘要
                        
                        # 提取来源和时间（尝试多种可能的class名和标签）
                        source_elem = div.find('div', class_='c-author') or div.find('div', class_='author') or div.find('span', class_='source') or div.find('span', class_='c-gray')
                        source = source_elem.text.strip() if source_elem else ""
                        
                        # 提取封面图片（如果有，尝试多种可能的位置）
                        img_elem = div.find('img') or div.find('div', class_='c-img')
                        cover = img_elem['src'] if img_elem and 'src' in img_elem.attrs else ""
                        
                        # 添加到结果列表（去重）
                        news_results.append({
                            'title': title,
                            'cover': cover,
                            'original_url': link,
                            'source': source
                        })
            
            # 随机延迟1-3秒，避免被反爬
            time.sleep(random.uniform(1, 3))
    
        # 更新进度为100%
        if progress_callback:
            progress_callback({
                'total_progress': 100,
                'page_progress': 100,
                'current_page': pages,
                'message': '采集完成！'
            })
        
        # 去重：根据标题和链接去重
        unique_results = []
        seen = set()
        for news in news_results:
            # 创建唯一标识
            key = (news['title'], news['original_url'])
            if key not in seen:
                seen.add(key)
                unique_results.append(news)
                # 如果达到指定数量，停止添加
                if len(unique_results) >= quantity:
                    break
        
        return unique_results
        
    except requests.RequestException as e:
        print(f"请求错误: {e}")
        return []
    except Exception as e:
        print(f"解析错误: {e}")
        return []

# 深度采集函数 - 从单个URL提取详细内容
def deep_crawl(url, rule=None):
    try:
        # 设置请求头
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36 Edg/142.0.0.0",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6",
        }
        
        # 如果有规则，使用规则中的请求头
        if rule and rule.get('request_headers'):
            headers.update(rule['request_headers'])
        
        # 发送请求
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        
        # 设置正确的编码
        response.encoding = response.apparent_encoding
        
        # 解析HTML
        soup = BeautifulSoup(response.text, 'lxml')
        
        # 提取标题
        title = ""
        if rule and rule.get('title_xpath'):
            # 使用规则中的标题xpath
            try:
                # 使用lxml的XPath功能
                from lxml import etree
                html = etree.HTML(response.content)
                title_elem = html.xpath(rule['title_xpath'])
                title = title_elem[0].text.strip() if title_elem else ""
            except Exception as e:
                print(f"使用规则标题xpath提取失败: {e}")
                title = soup.find('title').text.strip() if soup.find('title') else ""
        else:
            # 使用默认方法提取标题
            title = soup.find('title').text.strip() if soup.find('title') else ""
        
        # 提取正文内容
        content = ""
        if rule and rule.get('content_xpath'):
            # 使用规则中的内容xpath
            try:
                # 使用lxml的XPath功能
                from lxml import etree
                html = etree.HTML(response.content)
                content_elements = html.xpath(rule['content_xpath'])
                if content_elements:
                    # 使用BeautifulSoup处理提取到的元素
                    content_soup = BeautifulSoup(etree.tostring(content_elements[0]), 'lxml')
                    content = ' '.join(content_soup.stripped_strings)
            except Exception as e:
                print(f"使用规则内容xpath提取失败: {e}")
                content = ""
        
        # 如果没有规则或使用规则提取失败，使用默认方法
        if not content:
            # 尝试提取正文内容（使用多种常见的选择器）
            content_selectors = [
                'article',  # HTML5 article标签
                '.article-content',  # 常见的文章内容类名
                '.content',  # 常见的内容类名
                '#content',  # 常见的内容ID
                '.news-content',  # 新闻内容类名
                '.article-body',  # 文章主体类名
                '.main-content',  # 主要内容类名
            ]
            
            for selector in content_selectors:
                content_element = soup.select_one(selector)
                if content_element:
                    # 提取文本内容，去除多余的空白
                    content = ' '.join(content_element.stripped_strings)
                    break
            
            # 如果没有找到内容，尝试提取所有段落
            if not content:
                paragraphs = soup.find_all('p')
                content = ' '.join([p.text.strip() for p in paragraphs if p.text.strip()])
        
        # 提取所有图片
        images = []
        img_tags = soup.find_all('img')
        for img in img_tags:
            if 'src' in img.attrs:
                img_url = img['src']
                # 如果是相对路径，转换为绝对路径
                if not img_url.startswith('http'):
                    from urllib.parse import urljoin
                    img_url = urljoin(url, img_url)
                images.append(img_url)
        
        # 返回深度采集结果
        return {
            'title': title,
            'content': content,
            'images': images,
            'url': url
        }
        
    except requests.RequestException as e:
        print(f"请求错误: {e}")
        return None
    except Exception as e:
        print(f"解析错误: {e}")
        return None

def auto_update_rule(url, existing_rule=None):
    """
    自动检测并更新采集规则
    
    Args:
        url: 目标URL
        existing_rule: 现有的采集规则
        
    Returns:
        更新后的规则字典，如果不需要更新则返回None
    """
    try:
        # 创建会话
        session = requests.Session()
        
        # 设置默认请求头
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        # 如果有现有规则，使用其请求头
        if existing_rule and 'request_headers' in existing_rule:
            headers.update(existing_rule['request_headers'])
        
        response = session.get(url, headers=headers, timeout=10, allow_redirects=True)
        response.raise_for_status()
        
        # 解析HTML
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # 尝试自动检测标题和内容
        new_title_xpath = None
        new_content_xpath = None
        
        # 尝试多种常见的标题标签
        title_tags = soup.find_all(['h1', 'h2', 'h3'])
        if title_tags:
            # 找到文本最长的标题标签作为候选
            title_tag = max(title_tags, key=lambda tag: len(tag.get_text(strip=True)))
            if title_tag:
                # 生成XPath
                new_title_xpath = generate_xpath(title_tag)
        
        # 尝试多种常见的内容容器标签
        content_containers = soup.find_all(['div', 'article', 'section'], class_=['content', 'article', 'main', 'text'])
        if content_containers:
            # 找到包含最多段落的容器
            content_container = max(content_containers, key=lambda container: len(container.find_all('p')))
            if content_container:
                new_content_xpath = generate_xpath(content_container)
        
        # 如果找到了新的XPath，且与现有规则不同，则返回更新后的规则
        if existing_rule:
            if (new_title_xpath and new_title_xpath != existing_rule.get('title_xpath')) or \
               (new_content_xpath and new_content_xpath != existing_rule.get('content_xpath')):
                return {
                    'title_xpath': new_title_xpath or existing_rule.get('title_xpath'),
                    'content_xpath': new_content_xpath or existing_rule.get('content_xpath'),
                    'request_headers': existing_rule.get('request_headers', {})
                }
        else:
            # 如果没有现有规则但找到了新的XPath，返回新规则
            if new_title_xpath or new_content_xpath:
                return {
                    'title_xpath': new_title_xpath,
                    'content_xpath': new_content_xpath,
                    'request_headers': headers
                }
        
        return None
        
    except Exception as e:
        print(f"自动更新规则失败: {e}")
        return None

def generate_xpath(element):
    """
    从BeautifulSoup元素生成XPath
    
    Args:
        element: BeautifulSoup元素
        
    Returns:
        XPath字符串
    """
    components = []
    current = element
    while current.name != '[document]':
        selector = current.name
        if current.get('id'):
            selector += f"[@id='{current['id']}']"
        else:
            # 找到元素在父元素中的位置
            siblings = current.find_previous_siblings(current.name)
            selector += f"[{len(siblings) + 1}]"
        components.append(selector)
        current = current.parent
    components.reverse()
    return '/' + '/'.join(components)

# 测试函数
if __name__ == "__main__":
    keyword = "南昌"
    results = baidu_news_crawler(keyword)
    print(f"共找到 {len(results)} 条新闻")
    for i, news in enumerate(results[:5], 1):
        print(f"\n第 {i} 条新闻:")
        print(f"标题: {news['title']}")
        print(f"封面: {news['cover']}")
        print(f"原始URL: {news['original_url']}")
        print(f"来源: {news['source']}")
        
        # 测试深度采集
        print("\n深度采集测试:")
        deep_result = deep_crawl(news['original_url'])
        if deep_result:
            print(f"深度标题: {deep_result['title']}")
            print(f"内容长度: {len(deep_result['content'])} 字符")
            print(f"图片数量: {len(deep_result['images'])}")
        else:
            print("深度采集失败")