小红书搜索采集工具
基于 Python 和 DrissionPage 的小红书搜索内容采集工具，可自动登录并采集搜索结果。

功能特点
✅ 自动打开浏览器并登录小红书

✅ 支持关键词搜索采集

✅ 自动滚动加载更多内容

✅ 采集帖子链接、标题、作者、点赞数

✅ 实时保存采集结果

✅ 使用独立浏览器配置文件，不影响日常使用

环境要求
Python 3.7+

Microsoft Edge 浏览器

Windows 系统（支持其他系统但需调整浏览器路径）

安装步骤
1. 安装 Python 依赖
pip install DrissionPage
2. 配置浏览器路径
编辑脚本中的 BROWSER_PATH 变量：

python
# 32位 Edge
BROWSER_PATH = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

# 或 64位 Edge  
BROWSER_PATH = r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"
3. 设置搜索关键词
修改 KEYWORD 变量：

python
KEYWORD = "你要搜索的关键词"
使用方法
基本使用
直接运行脚本：

bash
python xhs_crawler.py
参数说明
脚本顶部可配置参数：

参数	说明	默认值
KEYWORD	搜索关键词	"杭州 西湖 机位"
BROWSER_PATH	Edge浏览器路径	系统默认路径
USER_DATA_DIR	浏览器数据目录	"./xhs_user"
MAX_SCROLLS	最大滚动次数	8
OUT_FILE	输出文件名	"results.json"
SCROLL_PAUSE_MIN/MAX	滚动间隔范围	0.6-1.5秒
SAVE_EVERY	每N次滚动保存一次	4
