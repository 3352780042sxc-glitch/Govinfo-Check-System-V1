from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SelectField, SubmitField, PasswordField, IntegerField
from wtforms.validators import DataRequired, Length, EqualTo, NumberRange

# 登录表单
class LoginForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired()])
    password = PasswordField('密码', validators=[DataRequired()])
    submit = SubmitField('登录')

# 用户注册表单
class RegisterForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired(), Length(min=2, max=50)])
    password = PasswordField('密码', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('确认密码', validators=[DataRequired(), EqualTo('password')])
    role_id = SelectField('角色', coerce=int)
    submit = SubmitField('注册')

class InfoForm(FlaskForm):
    title = StringField('标题', validators=[DataRequired(), Length(min=2, max=200)])
    content = TextAreaField('内容', validators=[DataRequired()])
    category = StringField('类别', validators=[DataRequired(), Length(min=2, max=100)])
    status = SelectField('状态', choices=[('待审核', '待审核'), ('已发布', '已发布'), ('已归档', '已归档')], default='待审核')
    submit = SubmitField('提交')

# 数据采集管理表单
class CrawlerForm(FlaskForm):
    source = SelectField('来源', choices=[('baidu', '百度新闻'), ('xinhua', '新华网')], default='baidu')
    keyword = StringField('搜索关键字', validators=[DataRequired(), Length(min=1, max=100)])
    quantity = IntegerField('数量', validators=[DataRequired(), NumberRange(min=1, max=100)], default=30)
    pages = IntegerField('页数', validators=[DataRequired(), NumberRange(min=1, max=10)], default=5)
    submit = SubmitField('开始采集')

# 采集规则表单
class CrawlRuleForm(FlaskForm):
    site_name = StringField('站点名称', validators=[DataRequired(), Length(min=2, max=100)])
    site_url = StringField('站点URL', validators=[DataRequired(), Length(min=5, max=200)])
    title_xpath = StringField('标题XPath', validators=[DataRequired(), Length(min=5, max=200)])
    content_xpath = StringField('内容XPath', validators=[DataRequired(), Length(min=5, max=200)])
    request_headers = TextAreaField('Request Headers（JSON格式）', validators=[DataRequired()])
    submit = SubmitField('保存')
