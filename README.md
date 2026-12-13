# YNU选课助手

云南大学选课辅助工具，提供 **Windows 桌面版、macOS 预览版和安卓预览版**，并保留 Linux 命令行存档。

[下载安卓 0.1.0 Preview 1](https://github.com/Eric10Z4/YNU-Course-Selection-Assistant/releases/tag/android-v0.1.0-preview.1) · [下载 Windows v2.5.0](https://github.com/Eric10Z4/YNU-Course-Selection-Assistant/releases/tag/v2.5.0) · [所有版本](https://github.com/Eric10Z4/YNU-Course-Selection-Assistant/releases) · [更新日志](CHANGELOG.md) · [历史与时间来源](docs/HISTORY.md)

跨平台开发：[开发流程](docs/DEVELOPMENT.md) · [平台路线与进度](docs/ROADMAP.md) · [验收矩阵](docs/TEST_MATRIX.md) · [安卓发布验证](docs/progress/2026-10-25-android-release.md)。安卓已提供固定签名的公开预览；Mac 保持现有未公证预览，付费签名公证暂缓；iOS 尚未实现。

## Windows v2.5.0

[下载 Windows x64 客户端](https://github.com/Eric10Z4/YNU-Course-Selection-Assistant/releases/download/v2.5.0/QiangKeWeb-v2.5.0-windows.exe) · [发布说明与校验值](https://github.com/Eric10Z4/YNU-Course-Selection-Assistant/releases/tag/v2.5.0)

首次打开会高亮实际按钮和输入框。点击高亮区域或「下一步」即可跟着操作，教程不会发起登录、选课或退选。可随时跳过，也可在右上角 **帮助与教程 → 重看教程** 再次体验。左侧的账号、定时、运行模式、高峰增强、邮箱提醒和配置管理均可原地展开。

选课或退选后断网时，程序会核对对应账号、批次和教学班。看到 **待核对** 时，请保持窗口打开，切到操作时的批次，打开 **已选课程 → 刷新**。如果查询仍然失败，请稍后再查。确认未选后可自行决定是否重新开始。关闭窗口会清除本次核对记录，重开后请先到教务系统确认结果。

展开左侧 **邮箱提醒**，填入完整的 QQ 邮箱地址及对应的 **SMTP 授权码**。两项可以都留空。通知发送失败不会再次选课。新保存的配置不写入登录密码和邮箱授权码，加载后请重新填写。旧版文件可能含明文凭据，请勿分享。

高峰增强启用时，起止分钟都应在 0 到 59 之间。课表中部分数据没有取回时，已加载的课程仍可查看，未加载的部分会提示刷新。详见[本次验证记录](docs/progress/2026-12-13-desktop-recovery.md)。

## 能做什么

| 功能 | Windows v2.5.0 | Linux 存档 |
| --- | --- | --- |
| 查询课程、选课批次、已选课程、个人课表 | 支持 | 支持 |
| 定时、多课程任务、运行日志、可选邮件通知 | 支持 | 支持 |
| 手动退选 | 界面确认 | 命令行命令 |
| 按当前页面识别课程类别，包括方案外/跨专业 | 支持 | 保留原始静态类别 |
| 使用方式 | 桌面窗口；缺少 PyWebView 时可用本地浏览器界面 | 配置文件与命令行 |

## Windows 使用

从 [Windows v2.5.0 下载页](https://github.com/Eric10Z4/YNU-Course-Selection-Assistant/releases/tag/v2.5.0) 下载 `QiangKeWeb-v2.5.0-windows.exe`。

打开后填写本人学号和密码，获取当前批次与课程类型，查询并加入目标课程，再根据界面配置启动时间。请确认开放时间和教学班。加载旧计划时需要重新核对批次及时间。本程序连接真实教务系统，开始任务和确认退选都会产生实际操作。

源码运行（Python 3.10+）：

```powershell
git clone https://github.com/Eric10Z4/YNU-Course-Selection-Assistant.git
cd YNU-Course-Selection-Assistant/windows
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe qiangke_web.py
```

桌面窗口需要系统可用的 WebView2 环境。自行打包请在 `windows` 目录使用 Python 3.12 x64 运行 `python build.py`。输出为 `dist/QiangKeWeb-v2.5.0-windows.exe`。详见 [构建说明](docs/BUILD.md)。

## macOS 验证版

首个 Mac 预发布版：[2.4.1 Preview 1 下载](https://github.com/Eric10Z4/YNU-Course-Selection-Assistant/releases/tag/macos-v2.4.1-preview.1)，提供 Apple Silicon 与 Intel 两份应用。当前为 ad-hoc 签名、未公证，下载后可能被 macOS 阻止打开；人工交互和真实学校业务仍待验收。发布流程和正式签名所需条件见 [Mac 发布指南](docs/MACOS_RELEASE.md)。

Apple Silicon 与 Intel 的原生构建、离线 OCR 和原生窗口/API/SSE 自动检查已通过，人工交互和真实业务仍待验收；证据见 [当前验证记录](docs/progress/2026-10-21-macos.md)。源码运行、两种芯片架构的构建及测试包说明见 [macOS 指南](docs/MACOS.md)。测试包与正式签名、公证分别记录。

## 安卓预览版

[0.1.0 Preview 1 下载页](https://github.com/Eric10Z4/YNU-Course-Selection-Assistant/releases/tag/android-v0.1.0-preview.1) 提供 `YNU-Course-Assistant-0.1.0-preview.1.apk`，面向 Android 8.0/API 26 及以上的 64 位 ARM 手机/平板，并包含模拟器使用的 x86_64。安装包、来源记录和校验方法见 [下载与校验](docs/RELEASES.md)。

安卓提供课程查询、串行限时任务、网络恢复核对、常驻通知停止、任务记录与手机/平板界面。API 26、35、36 的 x86_64 模拟器已完成离线自动检查，以及公开预览 APK 的全新安装和启动；ARM64 实体设备、真实学校业务、长时间锁屏和各厂商后台策略仍待验收。使用、更新与后台限制见 [安卓指南](docs/ANDROID.md)，确切提交和 CI 证据见 [发布记录](docs/progress/2026-10-25-android-release.md)。

## Linux 使用

```bash
cd linux
bash setup.sh
source venv/bin/activate
# 在本机编辑 config.json，填入本人账号和所需配置
python qiangke_cli.py batches
```

配置字段、课程查询与运行命令见 [原始 Linux 说明](linux/README_LINUX.md)。该压缩包没有明确版本号，不将它标为 Windows V2.4 的等价版本。

## 目录

```text
windows/           当前 V2.4 源码、找回的 OCR 模块、模型和构建资源
macos/             macOS 入口、构建与离线/原生 GUI 验证
android/           安卓原生容器、Python 任务适配、构建与离线设备检查
tests/             桌面行为、安卓恢复与发布检查
linux/             原始 Linux 压缩包解出的文件
archive/windows/   各版原始源码与两套打包工具，保持字节内容不变
archive/linux/     原始 Linux 压缩包
docs/              构建、下载、时间证据与文件清单
CHANGELOG.md       依据逐版源码差异重建的更新日志
```

## 版本与完整性

七个 Windows 源码版本从 PX0 V1.0 到 V2.4 均已保存，并建立版本标签；另有无对应源码的 PX10 成品存档。Windows 可执行文件放在 Releases 中，不放入 Git 源码历史。完整清单见 [下载与校验](docs/RELEASES.md)。

历史 Git 提交是本次按现存文件重建的：作者时间与提交者时间均使用对应的网盘修改时间，恢复的 `lite_ocr.py` 使用其旧目录修改时间。多个早期版本共享同一网盘时间，保留原值。新增仓库说明使用本次整理时间。详情见 [历史说明](docs/HISTORY.md)。

## 使用与配置

本项目不是学校官方客户端。仅使用本人有权操作的账号，并遵守学校选课规则。旧版 Windows 和 Linux 配置可能含明文密码或邮箱授权码；安卓密码默认只在当前进程，选择“记住密码”才经 Keystore 加密保存。勿将实际配置、日志、Cookie 或抓包文件上传到仓库；`.gitignore` 已忽略常见文件。停止任务可用界面停止按钮或命令行中断。

本次验证范围见 [验证记录](docs/VALIDATION.md)。未进行真实登录、选课、退选或当前学期接口兼容性测试。原始代码及素材的授权说明见 [NOTICE](NOTICE.md)。
