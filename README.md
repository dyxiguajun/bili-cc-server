<p align="center">
  <img src="web/icon-192.png" alt="Bili CC 图标" width="76">
</p>

<h1 align="center">Bili CC Server</h1>

<p align="center">在 NAS 上部署一套 B 站字幕服务，电脑和手机都能提取字幕。</p>

<p align="center">
  <a href="bili_cc/app.py"><img src="https://img.shields.io/badge/FastAPI-00766C?style=flat&amp;logo=fastapi&amp;logoColor=white" alt="FastAPI"></a>
  <a href="compose.yaml"><img src="https://img.shields.io/badge/Docker-1168B6?style=flat&amp;logo=docker&amp;logoColor=white" alt="Docker"></a>
  <a href="extension/manifest.json"><img src="https://img.shields.io/badge/Chrome%20MV3-305CA8?style=flat&amp;logo=googlechrome&amp;logoColor=white" alt="Chrome MV3"></a>
  <a href="android/README.md"><img src="https://img.shields.io/badge/Android-157555?style=flat&amp;logo=android&amp;logoColor=white" alt="Android"></a>
</p>

<p align="center">
  <a href="#网页提取">网页提取</a> ·
  <a href="#部署到-nas">快速部署</a> ·
  <a href="extension/README.md">Chrome</a> ·
  <a href="android/README.md">Android</a> ·
  <a href="#开发与测试">开发与测试</a> ·
  <a href="https://github.com/dyxiguajun/bili-cc-extractor#在电脑上运行">本机版</a> ·
  <a href="#技术栈与源码">技术栈与源码</a>
</p>

<p align="center">
  <img src="docs/images/web.webp" alt="网页版提取第 2 分 P 的中文字幕，显示 6 行预览、语言菜单、复制状态和下载 SRT 按钮" width="720">
  <br><sub>网页提取结果 · BV 号和字幕来自本地示例，复制操作使用测试剪贴板。</sub>
  <br><sub>壁纸：David Revoy 的 <a href="https://commons.wikimedia.org/wiki/File:2018-07-01_Adventure_by-David-Revoy.jpg">Adventure</a>（<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>，经裁切和调色）。</sub>
</p>

服务端读取 B 站视频**已有的字幕轨**，不做语音转写。多台设备可以共用一台 NAS 或 Linux 主机。只在一台电脑上用，选 [Bili CC Extractor 本机版](https://github.com/dyxiguajun/bili-cc-extractor#在电脑上运行)即可。

## 选一个入口

| 入口 | 怎么提取 |
| --- | --- |
| **Chrome** | 首次使用先在[浮窗设置](extension/README.md#安装与首次配置)填写服务的 HTTPS 根地址并授权。之后打开 B 站视频，点工具栏里的 Bili CC 图标。默认自动复制，也可在[浮窗](extension/README.md)中预览时间戳和切换字幕轨。 |
| **Android** | Android 10 及以上。先在 App 里测试并保存服务连接，再从 B 站分享视频。有可用的中文字幕时，App 会自动复制。也可以在 App 里手动提取并下载 SRT。[实机演示](#android-实机演示) |
| **网页** | 打开服务地址，粘贴视频链接或 BV 号。[提取字幕或下载 SRT](#网页提取) |

**安装与版本**：[Chrome 扩展 2.4.0](https://github.com/dyxiguajun/bili-cc-server/releases/tag/chrome-v2.4.0) 适用于 Chrome 116 及以上，发布附件只包含扩展。要[部署服务端 2.0.6](#部署到-nas) 或[构建 Android 客户端 1.1.1](android/README.md#构建)，请使用 `main` 分支源码。

部分字幕需要登录后才能看到。网页和 Chrome 浮窗可用哔哩哔哩 App 扫码，登录后再选择要提取的字幕轨。

## 网页提取

1. 打开[部署好的服务](#部署到-nas)，粘贴视频链接、BV 号或含短链接的分享文本。多分 P 视频请复制对应分 P 的链接，保留 `?p=2` 这样的参数。
2. 点「提取并复制」或按 `Enter`。若提示登录，点「登录 B 站」，用哔哩哔哩 App 扫码确认后，再点一次「提取并复制」。
3. 在下方核对视频标题、分 P 和字幕行数。有多条字幕轨时，切换「字幕语言」会重新提取并复制。要保留时间轴，点「下载 SRT」。同一时间段的多行字幕会保留在一起，段内的空白行会被移除。

如果浏览器拦截了自动复制，点「复制字幕」。仍未获授权时，网页会选中全文，用系统的复制命令即可。

电脑和手机都采用单列布局。点右上角的半圆图标，可选「跟随系统」「浅色」或「深色」。刷新页面会随机更换插画，阅读和切换字幕时背景保持不变。点页脚的「壁纸 · 作者名」可查看作品和许可。

## Android 实机演示

在 B 站点「分享 → 更多 → Bili CC 字幕」，或打开 App 手动粘贴链接。以下是 OPPO（ColorOS）实机截图，收录于 2026 年 11 月，已隐藏设备和连接信息。

<p align="center">
  <a href="docs/images/android-share.jpg"><img src="docs/images/android-share.jpg" alt="从 ColorOS 分享面板选择 Bili CC 字幕" height="310"></a>
  <a href="docs/images/android-extract.jpg"><img src="docs/images/android-extract.jpg" alt="App 首页的视频链接输入框、提取并复制按钮和字幕预览区" height="310"></a>
</p>

- **从 B 站分享**：有可提取的中文字幕时，App 会自动复制并提示「中文字幕已复制」。
- **手动提取**：输入链接、短链接或 BV 号，点「提取并复制」，再预览、复制或下载 SRT。需要登录时点右上角「B 站登录」。
- **[连接设置](android/README.md#连接设置)**：在首页点「设置」，逐条测试并保存。服务端 2.0.6 起可只填域名，App 会尝试 HTTPS 端口 443 和 8443。首选连接不可达时，按列表顺序尝试备用连接。

[Android 安装与配置说明](android/README.md)

## 部署到 NAS

准备一台能访问 B 站的 NAS 或 Linux 主机，安装 Docker Engine 和 Docker Compose。

```sh
git clone https://github.com/dyxiguajun/bili-cc-server.git
cd bili-cc-server
```

按[部署说明](docs/server.md)在仓库目录创建 `.env`，将 `BILI_PUBLIC_HOST` 设为访问服务的域名，不带协议和端口。如有其他入口，将域名用逗号分隔填入 `BILI_ADDITIONAL_HOSTS`。以下命令使用默认端口：

```sh
docker compose up --build -d --wait
curl --fail http://127.0.0.1:18743/healthz
```

返回 `"status":"ok"` 表示服务已启动。Android 自动探测 HTTPS 端口时，会检查响应中的 `"service":"bili-cc"`。

默认端口只绑定主机回环地址。按[部署说明](docs/server.md)配置 HTTPS 入口并限制访问范围，用浏览器打开服务地址，确认网页能提取字幕，再把同一个 HTTPS 根地址填到 Chrome 或 Android。局域网和 Tailscale 可以同时使用，见[局域网配置](ops/lan/README.md)。

扫码后，服务端会为当前会话保存 B 站登录凭据。只在自己信任的服务上登录；在共享设备上用完后，记得点「退出登录」。

## 技术栈与源码

| 功能 | 实现 |
| --- | --- |
| 服务端 | [FastAPI](bili_cc/app.py) 提供接口，[字幕模块](bili_cc/bili.py) 用同一份响应生成纯文本与 SRT。 |
| 浏览器 | [网页客户端](web/app.js) 处理预览和下载，[Chrome 扩展](extension/README.md) 从当前标签页发起提取。 |
| 手机与部署 | [Android 客户端](android/README.md) 接收分享链接。[Docker Compose](compose.yaml) 管理服务容器。 |

## 开发与测试

在仓库根目录使用 Python 3.12。网页由服务端直接提供，无需单独构建。

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements.txt
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m uvicorn bili_cc.app:app --host 127.0.0.1 --port 18743
```

打开 <http://localhost:18743/> 查看页面。若本机已用 Compose 启动服务，请换一个开发端口。

未安装 Playwright 时会跳过[网页测试](tests/test_web.py)。如已安装 Chrome，在另一个终端的仓库根目录运行：

```sh
.venv/bin/python -m pip install playwright
BILI_CC_TEST_CHANNEL=chrome .venv/bin/python tests/test_web.py -v
```

测试使用模拟的登录、字幕和剪贴板，不需要真实账号。

在 Windows 上，`test_mobile_theme_and_reduced_motion` 把内容宽度固定为 320 像素。使用经典滚动条的 Chrome 可能只留下 305 像素。遇到这一断言失败时，请检查页面是否发生横向溢出。[独立的测试修复](https://github.com/dyxiguajun/bili-cc-server/commit/61805bd9b01304b6377706b93dd9e986a5945a60)分别检查视口宽度和内容是否溢出。没有 Chrome 时可运行 `.venv/bin/python -m playwright install chromium`，再执行 `.venv/bin/python tests/test_web.py -v`。

修改界面前可查阅 [Web 与 Android 界面规范](docs/ui.md)。[反馈问题](https://github.com/dyxiguajun/bili-cc-server/issues)时请附上客户端版本和复现步骤，截图中请遮住服务地址、二维码和账号信息。

## 许可与致谢

项目自有代码采用 [MIT + NO CLAUDE (MITNC-1.0)](LICENSE)。随网页分发的插画和字体保留各自的许可：

- David Revoy 的插画采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，Tyson Tan 的 [Krita 吉祥物 Kiki 插画](https://krita.org/en/about/mascot/)采用 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。详见[逐幅作品、作者、原图和许可清单](web/xigua-art/catalogue.json)。图片经缩放、转换为 WebP，显示时按屏幕比例裁切并调整明暗；BY-SA 作品的处理版本沿用相同许可。
- [Inter](web/xigua-art/Inter-OFL.txt) 和 [Noto Sans SC](web/xigua-art/noto/OFL.txt) 均采用 SIL Open Font License 1.1。字体随服务提供，中文按需加载字形子集。
