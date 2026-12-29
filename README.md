# 荔园手记 · Django 多用户博客

Python 程序设计 19-1 与 19-5。首页按发布时间升序展示全部文章，时间相同时按主键升序排列。访客公开阅读，注册登录后发文，作者可以修改自己的文章。支持中文、换行、窄屏和表单错误回显。

## 从空目录运行

使用 Python 3.12、Git 和 SQLite（Python 自带）。下列命令适用于 Windows PowerShell。在 macOS/Linux 上使用 `python3` 创建环境，将 `.venv/Scripts/python.exe` 换为 `.venv/bin/python`。

```powershell
git clone https://github.com/JOBY-Yellow/szu-django-blog.git
cd szu-django-blog
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe manage.py migrate
.venv/Scripts/python.exe manage.py createsuperuser
.venv/Scripts/python.exe manage.py runserver
```

在终端自行设置管理员账户和密码。打开 [首页](http://127.0.0.1:8000/) 或 [管理后台](http://127.0.0.1:8000/admin/)。无需外部数据或前端构建。以下 `python` 指上面虚拟环境中的解释器。

## 手工验收

1. 管理员登录后台，在 Blogs → 文章中添加两篇短文，作者自动绑定。只想快速浏览时，可在空库运行 `python manage.py seed_demo`，创建两个不可登录的演示用户和两篇短文。已有文章或用户名冲突时跳过。
2. 退出后访问首页，核对作者、全文和时间顺序。打开 `/posts/new/` 应跳转登录。
3. 注册用户 A，点击“写文章”，填写标题和正文。发布后点击“编辑”，复制地址，修改后确认发布时间不变。
4. 在另一浏览器注册 B，打开 A 的编辑地址，应得到 403。回到首页可读 A 的文章。提交他人文章、伪造作者、缺少 CSRF 令牌的情况由自动测试覆盖。

## 复测

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test -v 2
python manage.py shell -c "exec(open('checks/queries.py').read())"
```

14 项测试使用临时数据库。查询实验在事务中生成临时用户及文章，结束时回滚。三列分别为文章量、逐篇取作者的 SQL 次数、用 `select_related("owner")` 的 SQL 次数。

```text
1  2  1
10 11 1
50 51 1
```

## 代码导览

| 路径 | 职责 |
| --- | --- |
| Blog/settings.py、Blog/urls.py | SQLite、上海时区、认证与文章路由 |
| blogs/models.py、migrations/ | BlogPost 外键、字段约束、排序与建表 |
| blogs/forms.py、views.py | 只接收标题与正文，编辑时先检查作者再绑定表单 |
| blogs/admin.py | 后台自动认领新文章，限制修改，关闭文章删除入口 |
| blogs/templates/、static/ | Django 模板、CSRF 令牌和响应式样式 |
| blogs/tests.py、checks/queries.py | 功能回归、权限边界及查询对照实验 |

标题限 120 字符，正文限 10000 字符，均拒绝纯空白。作者外键采用 CASCADE，删除用户会连带删除其文章。首页全量加载适合小规模演示。仅用于本地开发，DEBUG 已开启。首次运行生成 .local-key，数据库与密钥均已忽略。部署前需配置独立的 DJANGO_SECRET_KEY、关闭调试、设置域名与 HTTPS 并使用生产服务器。
