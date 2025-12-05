from flask import render_template, redirect, url_for, flash, request, current_app, jsonify, Response, session
from flask_login import login_user, current_user, logout_user, login_required
from app import app, db
from app.crawler import global_progress
import json
from datetime import datetime
from app.models import Info, User, Role, CrawlData, CrawlRule, DetailedCrawlContent, AIEngine
from app.forms import InfoForm, LoginForm, RegisterForm, CrawlerForm, CrawlRuleForm
from app.crawler import xinhua_news_crawler, baidu_news_crawler, deep_crawl, auto_update_rule

# 登录路由
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('index'))
        else:
            flash('登录失败，请检查用户名和密码', 'danger')
    return render_template('login.html', form=form, title='用户登录')

# 退出路由
@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('login'))

# 首页路由
@app.route('/')
@login_required
def index(): 
    info_count = Info.query.count()
    processed_count = Info.query.filter_by(status='已处理').count()
    return render_template('index.html', info_count=info_count, processed_count=processed_count)

@app.route('/info/list')
@login_required
def info_list():
    infos = Info.query.all()
    return render_template('info_list.html', infos=infos)

@app.route('/info/<int:info_id>')
@login_required
def info_detail(info_id):
    info = Info.query.get_or_404(info_id)
    return render_template('info_detail.html', info=info)

@app.route('/info/add', methods=['GET', 'POST'])
@login_required
def info_add():
    form = InfoForm()
    if form.validate_on_submit():
        info = Info(
            title=form.title.data,
            content=form.content.data,
            category=form.category.data,
            status=form.status.data
        )
        db.session.add(info)
        db.session.commit()
        flash('信息添加成功！', 'success')
        return redirect(url_for('info_list'))
    return render_template('info_add.html', form=form)

@app.route('/info/<int:info_id>/edit', methods=['GET', 'POST'])
@login_required
def info_edit(info_id):
    info = Info.query.get_or_404(info_id)
    form = InfoForm()
    if form.validate_on_submit():
        info.title = form.title.data
        info.content = form.content.data
        info.category = form.category.data
        info.status = form.status.data
        db.session.commit()
        flash('信息编辑成功！', 'success')
        return redirect(url_for('info_detail', info_id=info.id))
    elif request.method == 'GET':
        form.title.data = info.title
        form.content.data = info.content
        form.category.data = info.category
        form.status.data = info.status
    return render_template('info_edit.html', form=form, info=info)

@app.route('/info/<int:info_id>/delete')
@login_required
def info_delete(info_id):
    info = Info.query.get_or_404(info_id)
    db.session.delete(info)
    db.session.commit()
    flash('信息删除成功！', 'success')
    return redirect(url_for('info_list'))

# 角色管理路由
@app.route('/admin/roles')
@login_required
def role_list():
    # 只有管理员可以访问
    if current_user.role.name != '管理员':
        flash('没有权限访问该页面', 'danger')
        return redirect(url_for('index'))
    roles = Role.query.all()
    return render_template('admin/role_list.html', roles=roles)

# 用户管理路由
@app.route('/admin/users')
@login_required
def user_list():
    # 只有管理员可以访问
    if current_user.role.name != '管理员':
        flash('没有权限访问该页面', 'danger')
        return redirect(url_for('index'))
    users = User.query.all()
    return render_template('admin/user_list.html', users=users)

# 添加用户路由
@app.route('/admin/user/add', methods=['GET', 'POST'])
@login_required
def user_add():
    # 只有管理员可以访问
    if current_user.role.name != '管理员':
        flash('没有权限访问该页面', 'danger')
        return redirect(url_for('index'))
    form = RegisterForm()
    form.role_id.choices = [(role.id, role.name) for role in Role.query.all()]
    if form.validate_on_submit():
        user = User(username=form.username.data, role_id=form.role_id.data)
        user.password = form.password.data
        db.session.add(user)
        db.session.commit()
        flash('用户添加成功！', 'success')
        return redirect(url_for('user_list'))
    return render_template('admin/user_add.html', form=form)

# 系统设置路由
@app.route('/admin/settings', methods=['GET', 'POST'])
@login_required
def settings():
    # 只有管理员可以访问
    if current_user.role.name != '管理员':
        flash('没有权限访问该页面', 'danger')
        return redirect(url_for('index'))
    if request.method == 'POST':
        app_name = request.form.get('app_name')
        # 这里可以添加更多系统设置
        flash('系统设置已更新！', 'success')
        return redirect(url_for('settings'))
    return render_template('admin/settings.html')

# 数据采集管理路由
@app.route('/crawler', methods=['GET', 'POST'])
@login_required
def crawler():
    form = CrawlerForm()
    results = []
    keyword = None
    source = None
    
    if form.validate_on_submit():
        keyword = form.keyword.data
        pages = form.pages.data
        quantity = form.quantity.data
        source = form.source.data  # 获取爬虫来源选择
        
        if source == 'xinhua':
            flash(f'正在抓取新华网四川要闻关于"{keyword}"的数据...', 'info')
            # 调用新华网爬虫函数
            results = xinhua_news_crawler(keyword=keyword, pages=pages, quantity=quantity)
        else:
            flash(f'正在抓取关于"{keyword}"的百度新闻数据...', 'info')
            # 调用百度新闻爬虫函数
            results = baidu_news_crawler(keyword, pages=pages, quantity=quantity)
        
        if results:
            flash(f'抓取完成，共找到 {len(results)} 条新闻！', 'success')
        else:
            flash('没有找到新闻数据', 'warning')
    
    return render_template('crawler.html', form=form, results=results, keyword=keyword, source=source)

# 异步爬虫API（用于前端动态进度更新）
@app.route('/api/crawler', methods=['POST'])
@login_required
def api_crawler():
    keyword = request.json.get('keyword', '')
    pages = request.json.get('pages', 3)
    quantity = request.json.get('quantity', 30)
    source = request.json.get('source', 'baidu')  # 默认使用百度新闻
    
    if not keyword and source != 'xinhua':
        return jsonify({'error': '关键词不能为空'}), 400
    
    try:
        # 创建进度回调函数
        def progress_callback(progress_data):
            # 存储进度到全局变量
            global_progress['last'] = progress_data
            
        # 根据选择的来源调用不同的爬虫函数
        if source == 'xinhua':
            # 新华网爬虫使用关键词
            results = xinhua_news_crawler(keyword=keyword, pages=pages, quantity=quantity, progress_callback=progress_callback)
        else:
            # 默认使用百度新闻爬虫
            results = baidu_news_crawler(keyword=keyword, pages=pages, quantity=quantity, progress_callback=progress_callback)
        
        return jsonify({
            'success': True,
            'results': results,
            'count': len(results)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# SSE端点，用于发送进度更新
@app.route('/api/crawler/progress/<int:session_id>')
@login_required
def crawler_progress(session_id):
    def generate():
        # 发送初始消息
        yield f'data: {json.dumps({"total_progress": 0, "page_progress": 0, "message": "开始采集数据..."})}\n\n'
        
        last_progress = None
        # 持续发送进度更新
        for _ in range(300):  # 最多持续5分钟
            if global_progress.get('last') != last_progress:
                last_progress = global_progress.get('last')
                if last_progress:
                    yield f'data: {json.dumps(last_progress)}\n\n'
            
            import time
            time.sleep(0.5)  # 每0.5秒检查一次进度
    
    return Response(generate(), mimetype='text/event-stream')

@app.route('/deep_crawl', methods=['POST'])
@login_required
def deep_crawl_api():
    url = request.json.get('url')
    if not url:
        return jsonify({'error': 'URL不能为空'}), 400
    
    try:
        # 根据URL匹配采集规则
        rule = None
        from urllib.parse import urlparse
        try:
            url_parts = urlparse(url)
            domain = url_parts.netloc
            # 匹配包含该域名的规则
            rule = CrawlRule.query.filter(CrawlRule.site_url.contains(domain)).first()
        except Exception as e:
            print(f"解析URL失败: {e}")
        
        # 构建规则参数
        rule_params = None
        if rule:
            try:
                request_headers = json.loads(rule.request_headers)
                rule_params = {
                    'title_xpath': rule.title_xpath,
                    'content_xpath': rule.content_xpath,
                    'request_headers': request_headers
                }
            except json.JSONDecodeError as e:
                print(f"解析规则请求头失败: {e}")
                rule_params = None
        
        result = deep_crawl(url, rule_params)
        if result:
            return jsonify({'success': True, 'data': result})
        else:
            return jsonify({'success': False, 'error': '深度采集失败'})
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)})

@app.route('/save_crawl_data', methods=['POST'])
@login_required
def save_crawl_data():
    data = request.json.get('data')
    if not data or not isinstance(data, list):
        return jsonify({'error': '数据格式错误'}), 400
    
    saved_count = 0
    
    for item in data:
        try:
            # 创建新的采集数据记录
            crawl_data = CrawlData(
                title=item.get('title'),
                cover=item.get('cover'),
                original_url=item.get('original_url'),
                source=item.get('source') or '未知来源',
                is_deep_crawled=item.get('is_deep_crawled', False),
                deep_crawl_status=item.get('is_deep_crawled', False) and '已完成' or '未采集'
            )
            
            # 如果有深度采集内容，保存深度采集信息
            content = item.get('content')
            if content:
                crawl_data.content = content
                crawl_data.is_deep_crawled = True
                crawl_data.deep_crawl_status = '已完成'
                
                # 创建详细采集内容记录
                detailed_content = DetailedCrawlContent(
                    title=crawl_data.title,
                    content=content,
                    crawl_data=crawl_data
                )
                db.session.add(detailed_content)
            
            # 保存到数据库
            db.session.add(crawl_data)
            saved_count += 1
        
        except Exception as e:
            print(f"保存数据时出错: {e}")
            continue
    
    # 提交事务
    db.session.commit()
    
    return jsonify({'success': True, 'saved_count': saved_count})

# 处理Vite客户端请求（避免404错误）
@app.route('/@vite/client')
def vite_client():
    # 返回空的JavaScript文件
    return Response('', mimetype='application/javascript')

# 数据仓库管理路由
@app.route('/warehouse')
@login_required
def warehouse():
    # 获取数据仓库列表，支持分页
    page = request.args.get('page', 1, type=int)
    per_page = 20
    data = CrawlData.query.paginate(page=page, per_page=per_page, error_out=False)
    return render_template('warehouse.html', data=data)

# 数据仓库API接口（支持layui table组件）
@app.route('/warehouse/data')
@login_required
def warehouse_data():
    # 获取分页参数
    page = request.args.get('page', 1, type=int)
    limit = request.args.get('limit', 10, type=int)
    
    # 获取搜索参数
    content = request.args.get('content', '')
    source = request.args.get('source', '')
    
    # 构建查询
    query = CrawlData.query
    
    # 添加搜索条件
    if content:
        query = query.filter(CrawlData.title.contains(content))
    if source:
        query = query.filter(CrawlData.source.contains(source))
    
    # 执行分页查询
    total = query.count()
    data = query.paginate(page=page, per_page=limit, error_out=False)
    
    # 构建返回数据
    result = {
        'code': 0,
        'msg': '',
        'count': total,
        'data': []
    }
    
    # 转换为前端需要的格式
    for item in data.items:
        # 获取关联的采集规则
        rules = [rule.id for rule in item.rules]
        result['data'].append({
            'id': item.id,
            'title': item.title,
            'source': item.source,
            'original_url': item.original_url,
            'is_deep_crawled': item.is_deep_crawled,
            'deep_crawl_status': item.deep_crawl_status,
            'created_at': item.created_at,
            'rules': rules
        })
    
    return jsonify(result)

@app.route('/warehouse/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def warehouse_edit(id):
    item = CrawlData.query.get_or_404(id)
    # 获取所有采集规则
    all_rules = CrawlRule.query.all()
    
    if request.method == 'POST':
        # 更新数据
        item.title = request.form.get('title', item.title)
        item.content = request.form.get('content', item.content)
        item.source = request.form.get('source', item.source)
        item.original_url = request.form.get('original_url', item.original_url)
        item.cover = request.form.get('cover', item.cover)
        item.is_deep_crawled = request.form.get('is_deep_crawled') == 'true'
        item.deep_crawl_status = request.form.get('deep_crawl_status', item.deep_crawl_status)
        
        # 处理关联的采集规则
        selected_rule_ids = request.form.getlist('rule_ids')
        
        # 清除现有关联
        item.rules = []
        
        # 添加新关联
        for rule_id in selected_rule_ids:
            rule = CrawlRule.query.get(rule_id)
            if rule:
                item.rules.append(rule)
        
        try:
            db.session.commit()
            flash('数据更新成功！', 'success')
            return redirect(url_for('warehouse'))
        except Exception as e:
            db.session.rollback()
            flash(f'数据更新失败: {str(e)}', 'danger')
    
    return render_template('warehouse_edit.html', item=item, all_rules=all_rules)

@app.route('/warehouse/<int:id>/delete', methods=['POST'])
@login_required
def warehouse_delete(id):
    try:
        item = CrawlData.query.get_or_404(id)
        db.session.delete(item)
        db.session.commit()
        return jsonify({'success': True, 'message': '数据删除成功！'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'数据删除失败: {str(e)}'})

@app.route('/warehouse/<int:id>/preview', methods=['GET'])
@login_required
def warehouse_preview(id):
    try:
        # 获取数据
        item = CrawlData.query.get_or_404(id)
        
        # 从DetailedCrawlContent表获取内容
        content = ''
        if item.detailed_content:
            content = item.detailed_content.content
        
        # 构建预览数据
        preview_data = {
            'id': item.id,
            'title': item.title,
            'source': item.source,
            'original_url': item.original_url,
            'created_at': item.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'is_deep_crawled': item.is_deep_crawled,
            'deep_crawl_status': item.deep_crawl_status,
            'content': content
        }
        
        return jsonify({'success': True, 'data': preview_data})
    except Exception as e:
        return jsonify({'success': False, 'message': f'获取预览数据失败: {str(e)}'})

@app.route('/warehouse/<int:id>/crawl', methods=['POST'])
@login_required
def warehouse_crawl(id):
    try:
        item = CrawlData.query.get_or_404(id)
        
        # 执行深度采集
        item.deep_crawl_status = '进行中'
        db.session.commit()
        
        result = None
        used_rule = None
        
        # 优先使用用户关联的规则进行采集
        if item.rules and len(item.rules) > 0:
            print(f"使用用户关联的规则进行采集，共{len(item.rules)}个规则")
            for rule in item.rules:
                try:
                    # 构建规则参数
                    request_headers = json.loads(rule.request_headers)
                    rule_params = {
                        'title_xpath': rule.title_xpath,
                        'content_xpath': rule.content_xpath,
                        'request_headers': request_headers
                    }
                    
                    # 执行采集
                    result = deep_crawl(item.original_url, rule_params)
                    
                    if result and (result['title'] or result['content']):
                        used_rule = rule
                        break
                    else:
                        print(f"使用规则{rule.site_name}采集失败，尝试下一个规则")
                except Exception as e:
                    print(f"使用规则{rule.site_name}时发生错误: {e}")
                    continue
        
        # 如果没有关联规则或所有关联规则都失败，使用原有的自动匹配规则的逻辑
        if not result:
            print("没有关联规则或所有关联规则都失败，使用自动匹配规则")
            rule = None
            if item.source:
                # 先尝试根据来源匹配
                rule = CrawlRule.query.filter(CrawlRule.site_name.contains(item.source)).first()
            
            # 如果根据来源没有匹配到规则，根据URL匹配
            if not rule and item.original_url:
                from urllib.parse import urlparse
                try:
                    url_parts = urlparse(item.original_url)
                    domain = url_parts.netloc
                    # 匹配包含该域名的规则
                    rule = CrawlRule.query.filter(CrawlRule.site_url.contains(domain)).first()
                except Exception as e:
                    print(f"解析URL失败: {e}")
            
            # 构建规则参数
            rule_params = None
            if rule:
                try:
                    request_headers = json.loads(rule.request_headers)
                    rule_params = {
                        'title_xpath': rule.title_xpath,
                        'content_xpath': rule.content_xpath,
                        'request_headers': request_headers
                    }
                    used_rule = rule
                except json.JSONDecodeError as e:
                    print(f"解析规则请求头失败: {e}")
                    rule_params = None
            
            # 执行深度采集
            result = deep_crawl(item.original_url, rule_params)
        
        if result:
            # 更新数据
            item.title = result['title'] or item.title
            item.content = result['content'] or item.content
            item.is_deep_crawled = True
            item.deep_crawl_status = '已完成'
            
            # 创建或更新详细采集内容
            if item.detailed_content:
                # 更新已有内容
                item.detailed_content.title = result['title'] or item.title
                item.detailed_content.content = result['content'] or ''
            else:
                # 创建新内容
                detailed_content = DetailedCrawlContent(
                    crawl_data_id=item.id,
                    title=result['title'] or item.title,
                    content=result['content'] or ''
                )
                db.session.add(detailed_content)
            
            # 检查是否需要自动更新规则
            if used_rule and not result['content']:
                # 如果使用规则没有提取到内容，尝试自动更新规则
                print(f"尝试自动更新规则: {used_rule.site_name}")
                updated_rule = auto_update_rule(item.original_url, rule_params)
                
                if updated_rule:
                    try:
                        used_rule.title_xpath = updated_rule['title_xpath']
                        used_rule.content_xpath = updated_rule['content_xpath']
                        used_rule.request_headers = json.dumps(updated_rule['request_headers'])
                        used_rule.updated_at = datetime.utcnow()
                        db.session.commit()
                        print(f"规则已更新: {used_rule.site_name}")
                    except Exception as e:
                        print(f"更新规则到数据库失败: {e}")
                        db.session.rollback()
            
            db.session.commit()
            return jsonify({'success': True, 'message': '详细内容采集成功！'})
        else:
            item.deep_crawl_status = '已失败'
            db.session.commit()
            return jsonify({'success': False, 'message': '详细内容采集失败！'})
    except Exception as e:
        if 'item' in locals():
            item.deep_crawl_status = '已失败'
            db.session.commit()
        return jsonify({'success': False, 'message': f'详细内容采集失败: {str(e)}'})

@app.route('/warehouse/batch_delete', methods=['POST'])
@login_required
def warehouse_batch_delete():
    try:
        data = request.get_json()
        ids = data.get('ids', [])
        
        if not ids:
            return jsonify({'success': False, 'message': '请选择要删除的数据！'})
        
        success_count = 0
        fail_count = 0
        
        for id in ids:
            try:
                item = CrawlData.query.get_or_404(id)
                
                # 先删除关联的详细内容（如果有）
                if hasattr(item, 'detailed_content') and item.detailed_content:
                    db.session.delete(item.detailed_content)
                
                # 删除主数据
                db.session.delete(item)
                success_count += 1
            except Exception as e:
                fail_count += 1
        
        db.session.commit()
        
        if fail_count == 0:
            return jsonify({'success': True, 'message': f'成功删除{success_count}条数据！'})
        else:
            return jsonify({'success': True, 'message': f'部分删除成功：{success_count}条成功，{fail_count}条失败！'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'批量删除失败: {str(e)}'})


@app.route('/warehouse/batch_crawl', methods=['POST'])
@login_required
def warehouse_batch_crawl():
    try:
        data = request.get_json()
        ids = data.get('ids', [])
        
        if not ids:
            return jsonify({'success': False, 'message': '请选择要采集的数据！'})
        
        success_count = 0
        fail_count = 0
        
        for id in ids:
            try:
                item = CrawlData.query.get_or_404(id)
                
                # 执行深度采集
                item.deep_crawl_status = '进行中'
                db.session.commit()
                
                result = None
                used_rule = None
                
                # 优先使用用户关联的规则进行采集
                if item.rules and len(item.rules) > 0:
                    print(f"使用用户关联的规则进行批量采集，共{len(item.rules)}个规则")
                    for rule in item.rules:
                        try:
                            # 构建规则参数
                            request_headers = json.loads(rule.request_headers)
                            rule_params = {
                                'title_xpath': rule.title_xpath,
                                'content_xpath': rule.content_xpath,
                                'request_headers': request_headers
                            }
                            
                            # 执行采集
                            result = deep_crawl(item.original_url, rule_params)
                            
                            if result and (result['title'] or result['content']):
                                used_rule = rule
                                break
                            else:
                                print(f"使用规则{rule.site_name}采集失败，尝试下一个规则")
                        except Exception as e:
                            print(f"使用规则{rule.site_name}时发生错误: {e}")
                            continue
                
                # 如果没有关联规则或所有关联规则都失败，使用原有的自动匹配规则的逻辑
                if not result:
                    print("没有关联规则或所有关联规则都失败，使用自动匹配规则")
                    rule = None
                    if item.source:
                        # 先尝试根据来源匹配
                        rule = CrawlRule.query.filter(CrawlRule.site_name.contains(item.source)).first()
                    
                    # 如果根据来源没有匹配到规则，根据URL匹配
                    if not rule and item.original_url:
                        from urllib.parse import urlparse
                        try:
                            url_parts = urlparse(item.original_url)
                            domain = url_parts.netloc
                            # 匹配包含该域名的规则
                            rule = CrawlRule.query.filter(CrawlRule.site_url.contains(domain)).first()
                        except Exception as e:
                            print(f"解析URL失败: {e}")
                    
                    # 构建规则参数
                    rule_params = None
                    if rule:
                        try:
                            request_headers = json.loads(rule.request_headers)
                            rule_params = {
                                'title_xpath': rule.title_xpath,
                                'content_xpath': rule.content_xpath,
                                'request_headers': request_headers
                            }
                            used_rule = rule
                        except json.JSONDecodeError as e:
                            print(f"解析规则请求头失败: {e}")
                            rule_params = None
                    
                    # 执行深度采集
                    result = deep_crawl(item.original_url, rule_params)
                
                if result:
                    # 更新数据
                    item.title = result['title'] or item.title
                    item.content = result['content'] or item.content
                    item.is_deep_crawled = True
                    item.deep_crawl_status = '已完成'
                    
                    # 创建或更新详细采集内容
                    if item.detailed_content:
                        # 更新已有内容
                        item.detailed_content.title = result['title'] or item.title
                        item.detailed_content.content = result['content'] or ''
                    else:
                        # 创建新内容
                        detailed_content = DetailedCrawlContent(
                            crawl_data_id=item.id,
                            title=result['title'] or item.title,
                            content=result['content'] or ''
                        )
                        db.session.add(detailed_content)
                    
                    success_count += 1
                else:
                    item.deep_crawl_status = '已失败'
                    fail_count += 1
                    
                    # 如果使用规则没有提取到内容，尝试自动更新规则
                    if used_rule and rule_params:
                        print(f"尝试自动更新规则: {used_rule.site_name}")
                        updated_rule = auto_update_rule(item.original_url, rule_params)
                        
                        if updated_rule:
                            try:
                                used_rule.title_xpath = updated_rule['title_xpath']
                                used_rule.content_xpath = updated_rule['content_xpath']
                                used_rule.request_headers = json.dumps(updated_rule['request_headers'])
                                used_rule.updated_at = datetime.utcnow()
                                db.session.commit()
                                print(f"规则已更新: {used_rule.site_name}")
                            except Exception as e:
                                print(f"更新规则到数据库失败: {e}")
                                db.session.rollback()
                
                db.session.commit()
            except Exception as e:
                fail_count += 1
                if 'item' in locals():
                    item.deep_crawl_status = '已失败'
                    db.session.commit()
                continue
        
        message = f'批量采集完成！成功{success_count}条，失败{fail_count}条'
        return jsonify({'success': True, 'message': message})
    except Exception as e:
        return jsonify({'success': False, 'message': f'批量采集失败: {str(e)}'})

@app.route('/warehouse/ai_analysis/<int:id>', methods=['POST'])
@login_required
def warehouse_ai_analysis(id):
    # 预留AI解析分析接口
    item = CrawlData.query.get_or_404(id)
    
    try:
        # 这里将预留AI分析的实现位置
        # 目前只是返回基本信息
        return jsonify({
            'success': True,
            'message': 'AI解析接口已预留，将在后期实现',
            'item_id': item.id,
            'item_title': item.title
        })
    except Exception as e:
        return jsonify({'success': False, 'message': f'请求失败: {str(e)}'})

# 采集规则库管理路由
@app.route('/crawl_rules')
@login_required
def crawl_rules():
    # 获取采集规则列表，支持分页
    page = request.args.get('page', 1, type=int)
    per_page = 20
    rules = CrawlRule.query.paginate(page=page, per_page=per_page, error_out=False)
    return render_template('crawl_rules.html', rules=rules)

@app.route('/crawl_rules/add', methods=['GET', 'POST'])
@login_required
def crawl_rules_add():
    form = CrawlRuleForm()
    
    if form.validate_on_submit():
        try:
            headers_str = form.request_headers.data.strip()
            headers_json = {}
            
            # 尝试解析JSON格式
            try:
                headers_json = json.loads(headers_str)
            except json.JSONDecodeError:
                # 如果不是JSON格式，尝试解析为普通文本格式（浏览器复制的格式）
                headers_json = {}
                lines = headers_str.split('\n')
                for line in lines:
                    line = line.strip()
                    if line and ':' in line:
                        key, value = line.split(':', 1)
                        headers_json[key.strip()] = value.strip()
            
            # 创建新的采集规则
            rule = CrawlRule(
                site_name=form.site_name.data,
                site_url=form.site_url.data,
                title_xpath=form.title_xpath.data,
                content_xpath=form.content_xpath.data,
                request_headers=json.dumps(headers_json, ensure_ascii=False, indent=2)
            )
            
            # 保存到数据库
            db.session.add(rule)
            db.session.commit()
            
            flash('采集规则添加成功！', 'success')
            return redirect(url_for('crawl_rules'))
        except Exception as e:
            db.session.rollback()
            flash(f'添加失败: {str(e)}', 'danger')
    
    return render_template('crawl_rules_add.html', form=form)

@app.route('/crawl_rules/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def crawl_rules_edit(id):
    rule = CrawlRule.query.get_or_404(id)
    form = CrawlRuleForm(obj=rule)
    
    # 获取所有数据仓库项目和当前规则已关联的数据仓库项目
    all_crawl_data = CrawlData.query.order_by(CrawlData.created_at.desc()).all()
    associated_crawl_data_ids = [item.id for item in rule.crawl_data_list]
    
    if form.validate_on_submit():
        try:
            headers_str = form.request_headers.data.strip()
            headers_json = {}
            
            # 尝试解析JSON格式
            try:
                headers_json = json.loads(headers_str)
            except json.JSONDecodeError:
                # 如果不是JSON格式，尝试解析为普通文本格式（浏览器复制的格式）
                headers_json = {}
                lines = headers_str.split('\n')
                for line in lines:
                    line = line.strip()
                    if line and ':' in line:
                        key, value = line.split(':', 1)
                        headers_json[key.strip()] = value.strip()
            
            # 更新采集规则
            rule.site_name = form.site_name.data
            rule.site_url = form.site_url.data
            rule.title_xpath = form.title_xpath.data
            rule.content_xpath = form.content_xpath.data
            rule.request_headers = json.dumps(headers_json, ensure_ascii=False, indent=2)
            
            # 处理数据仓库关联
            selected_crawl_data_ids = request.form.getlist('crawl_data_ids')
            selected_crawl_data_ids = list(map(int, selected_crawl_data_ids))
            
            # 清除当前规则与数据仓库项目的所有关联
            rule.crawl_data_list = []
            
            # 添加新的关联
            for data_id in selected_crawl_data_ids:
                crawl_data = CrawlData.query.get(data_id)
                if crawl_data:
                    rule.crawl_data_list.append(crawl_data)
            
            # 保存到数据库
            db.session.commit()
            
            flash('采集规则更新成功！', 'success')
            return redirect(url_for('crawl_rules'))
        except Exception as e:
            db.session.rollback()
            flash(f'更新失败: {str(e)}', 'danger')
    
    # 表单初始化时将request_headers以格式化的JSON显示
    if request.method == 'GET':
        form.request_headers.data = rule.request_headers
    
    return render_template('crawl_rules_edit.html', form=form, rule=rule, all_crawl_data=all_crawl_data, associated_crawl_data_ids=associated_crawl_data_ids)

@app.route('/crawl_rules/<int:id>/delete', methods=['POST'])
@login_required
def crawl_rules_delete(id):
    try:
        rule = CrawlRule.query.get_or_404(id)
        db.session.delete(rule)
        db.session.commit()
        return jsonify({'success': True, 'message': '采集规则删除成功！'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'删除失败: {str(e)}'})

@app.route('/crawl_rules/<int:id>/copy', methods=['POST'])
@login_required
def crawl_rules_copy(id):
    try:
        # 获取要复制的规则
        rule = CrawlRule.query.get_or_404(id)
        
        # 创建新规则，复制原规则的所有属性
        new_rule = CrawlRule(
            site_name=rule.site_name + ' (复制)',  # 为新规则添加标识
            site_url=rule.site_url,
            title_xpath=rule.title_xpath,
            content_xpath=rule.content_xpath,
            request_headers=rule.request_headers
        )
        
        # 保存到数据库
        db.session.add(new_rule)
        db.session.commit()
        
        return jsonify({'success': True, 'message': '采集规则复制成功！'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'复制失败: {str(e)}'})

@app.route('/crawl_rules/all')
@login_required
def crawl_rules_all():
    """获取所有采集规则的列表"""
    try:
        rules = CrawlRule.query.all()
        rules_data = []
        for rule in rules:
            rules_data.append({
                'id': rule.id,
                'site_name': rule.site_name,
                'site_url': rule.site_url
            })
        return jsonify({'success': True, 'rules': rules_data})
    except Exception as e:
        return jsonify({'success': False, 'message': f'获取规则列表失败: {str(e)}'})

@app.route('/warehouse/batch_associate_rules', methods=['POST'])
@login_required
def warehouse_batch_associate_rules():
    """批量关联采集规则到选中的数据"""
    try:
        data = request.get_json()
        ids = data.get('ids', [])
        rule_ids = data.get('rule_ids', [])
        
        if not ids:
            return jsonify({'success': False, 'message': '请选择要关联规则的数据！'})
        
        if not rule_ids:
            return jsonify({'success': False, 'message': '请选择要关联的采集规则！'})
        
        # 批量关联规则
        for id in ids:
            item = CrawlData.query.get_or_404(id)
            
            # 清除现有关联
            item.rules = []
            
            # 添加新关联
            for rule_id in rule_ids:
                rule = CrawlRule.query.get_or_404(rule_id)
                item.rules.append(rule)
        
        db.session.commit()
        return jsonify({'success': True, 'message': f'成功为{len(ids)}条数据关联了采集规则！'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'批量关联规则失败: {str(e)}'})

@app.route('/warehouse/auto_associate_rules', methods=['POST'])
@login_required
def warehouse_auto_associate_rules():
    """根据source和original_url自动关联采集规则"""
    try:
        data = request.get_json()
        ids = data.get('ids', [])
        
        if not ids:
            return jsonify({'success': False, 'message': '请选择要自动关联的数据！'})
        
        # 获取所有采集规则
        all_rules = CrawlRule.query.all()
        associated_count = 0
        
        # 批量自动关联采集规则
        for id in ids:
            item = CrawlData.query.get_or_404(id)
            source = item.source
            url = item.original_url
            
            # 清除现有关联
            item.rules = []
            
            # 查找匹配的规则
            for rule in all_rules:
                # 检查source是否包含site_name或者URL是否包含site_url的主机名部分
                if (source and rule.site_name in source) or (url and rule.site_url in url):
                    item.rules.append(rule)
                    associated_count += 1
                    break  # 只关联第一个匹配的规则
        
        db.session.commit()
        return jsonify({'success': True, 'message': f'自动关联采集规则成功！共关联了{associated_count}条数据。'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'自动关联采集规则失败: {str(e)}'})

# AI引擎管理路由
@app.route('/ai_engines')
@login_required
def ai_engines():
    """AI引擎列表页面"""
    engines = AIEngine.query.all()
    return render_template('ai_engines.html', engines=engines)

@app.route('/ai_engines/<int:engine_id>/chat', methods=['GET', 'POST'])
@login_required
def ai_chat(engine_id):
    """AI模型对话测试页面"""
    import datetime
    import requests
    import json
    
    # 获取AI引擎信息
    ai_engine = AIEngine.query.get_or_404(engine_id)
    
    if request.method == 'GET':
        # 显示聊天界面
        current_time = datetime.datetime.now().strftime('%H:%M:%S')
        return render_template('ai_chat.html', ai_engine=ai_engine, current_time=current_time)
    
    elif request.method == 'POST':
        # 处理聊天消息
        try:
            user_message = request.form.get('message')
            
            # 构建请求数据
            payload = {
                "model": ai_engine.model_name,
                "messages": [
                    {"role": "system", "content": "You are a helpful assistant."},
                    {"role": "user", "content": user_message}
                ],
                "temperature": 0.7
            }
            
            # 设置请求头
            headers = {
                "Authorization": f"Bearer {ai_engine.api_key}",
                "Content-Type": "application/json"
            }
            
            # 发送请求到AI模型
            response = requests.post(ai_engine.api_url, headers=headers, json=payload)
            response.raise_for_status()
            
            # 解析响应
            result = response.json()
            ai_response = result['choices'][0]['message']['content']
            
            return jsonify({'success': True, 'response': ai_response})
            
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})

@app.route('/ai_engines/add', methods=['GET', 'POST'])
@login_required
def ai_engines_add():
    """添加AI引擎页面"""
    if request.method == 'POST':
        try:
            service_name = request.form.get('service_name')
            api_url = request.form.get('api_url')
            api_key = request.form.get('api_key')
            model_name = request.form.get('model_name')
            is_active = request.form.get('is_active') == 'on'
            
            engine = AIEngine(
                service_name=service_name,
                api_url=api_url,
                api_key=api_key,
                model_name=model_name,
                is_active=is_active
            )
            
            db.session.add(engine)
            db.session.commit()
            
            flash('AI引擎添加成功！', 'success')
            return redirect(url_for('ai_engines'))
        except Exception as e:
            db.session.rollback()
            flash(f'添加失败: {str(e)}', 'danger')
    
    return render_template('ai_engines_add.html')

@app.route('/ai_engines/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def ai_engines_edit(id):
    """编辑AI引擎页面"""
    engine = AIEngine.query.get_or_404(id)
    
    if request.method == 'POST':
        try:
            engine.service_name = request.form.get('service_name')
            engine.api_url = request.form.get('api_url')
            engine.api_key = request.form.get('api_key')
            engine.model_name = request.form.get('model_name')
            engine.is_active = request.form.get('is_active') == 'on'
            
            db.session.commit()
            
            flash('AI引擎编辑成功！', 'success')
            return redirect(url_for('ai_engines'))
        except Exception as e:
            db.session.rollback()
            flash(f'编辑失败: {str(e)}', 'danger')
    
    return render_template('ai_engines_edit.html', engine=engine)

@app.route('/ai_engines/<int:id>/delete', methods=['POST'])
@login_required
def ai_engines_delete(id):
    """删除AI引擎"""
    try:
        engine = AIEngine.query.get_or_404(id)
        db.session.delete(engine)
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'AI引擎删除成功！'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'删除失败: {str(e)}'})

@app.route('/ai_engines/<int:id>/toggle', methods=['POST'])
@login_required
def ai_engines_toggle(id):
    """切换AI引擎的启用状态"""
    try:
        engine = AIEngine.query.get_or_404(id)
        engine.is_active = not engine.is_active
        db.session.commit()
        
        return jsonify({'success': True, 'message': f'AI引擎已{"启用" if engine.is_active else "禁用"}！', 'is_active': engine.is_active})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'操作失败: {str(e)}'})
