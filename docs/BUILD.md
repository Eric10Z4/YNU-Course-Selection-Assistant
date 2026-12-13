# 运行与构建

## 桌面源码回归检查

在仓库根目录运行以下命令。Python 测试使用替身和临时目录，无需学校账号。Android 页面语法检查需要 Node.js。

```sh
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 -m compileall -q windows linux macos android/app/src/main/python tests
node --check android/app/src/main/assets/mobile/app.js
node --check windows/desktop_ui.js
node --check windows/desktop_guide.js
git diff --check
```

桌面交互验证可在隔离的本机环境中完成。检查切换批次时旧列表是否立即清空，以及刷新结果未知的教学班时是否避免重复请求。参见[桌面修复记录](progress/2026-12-13-desktop-recovery.md)。

已安装 Playwright 和 Chromium 的 Windows 环境可运行 `python -B -X utf8 tests/verify_windows_guide.py`。脚本检查高亮框位置、提示卡边界、模拟点击、跳过与重看，并在 `reports/windows-guide/` 生成截图和 JSON。可通过 `AUDIT_BROWSER` 指定本机 Chromium 可执行文件。该脚本不会调用真实选课接口。

## Windows v2.5.0

`windows/` 已放齐一个入口 `qiangke_web.py`、`lite_ocr.py`、`ocr_model.onnx`、`ocr_charset.json`、图标、背景与 `build.py`。最初导入时主源码与网盘 V2.4 文件逐字节相同；2026-10-21 起活动源码增加桌面平台适配，原始 V2.4 快照仍在 `archive/windows/source/qiangke_web V2.4.py`。独立 OCR 模块从开发记录指向的旧打包目录找回。

源码运行需安装 `windows/requirements.txt` 和系统 WebView2。打包使用 Windows x64、Python 3.12 x64，入口固定为 `windows/qiangke_web.py`，版本来自其中的 `WINDOWS_VERSION`。

```powershell
cd windows
py -3.12 build.py
```

默认方式会创建或复用 `.build_venv`，联网安装 `requirements-build.txt` 固定的构建依赖。已有完整依赖的环境可运行 `python -B build.py --use-current`，跳过安装。此次正式包采用后者。

- 输出为 `dist/QiangKeWeb-v2.5.0-windows.exe` 及 `dist/build-report.json`。不将构建目录、EXE 或本机配置提交到 Git。
- 构建会核对 x64 图形界面标记、版本、入口及 Python 模块，检查图标、背景、模型、字符表和四个 `desktop_ui` / `desktop_guide` 的 CSS、JS 文件。原图及 OCR 文件按固定 SHA-256 检查。
- 分发前验证隔离状态下两次启动、首次教程及重看、折叠设置和正常退出。客户端访问真实教务服务，验证启动时无需填写真实账号。
- 本版未进行 Authenticode 签名。通过 GitHub Releases 提供 EXE 和 `SHA256SUMS.txt`。发布前确认 EXE 与源文件、版本和本地验证记录一致。

## macOS

独立入口和原生构建见 [macOS 指南](MACOS.md)。构建及验证在 macOS 环境运行，不调用 Windows 的 `build.py`。Windows 打包时新增的 `desktop_support.py` 由依赖分析收集。

## 历史版本

- `archive/windows/source/` 保留七个原始源码快照；V1.0 至 V2.2.1 使用 ddddocr。
- `archive/windows/build-pre-2.3/` 是原来的早期构建目录，随附主源码内容与 V2.0 相同。
- `archive/windows/build-2.3-plus/` 是原来的 V2.3 构建目录，包含内嵌 OCR 的 V2.3 主源码。
- 历史标签是按文件日期重建的增量快照，不保证每个标签当时已经包含后来归档的全部构建资源。完整可浏览的归档位于最新 main。

## 复现边界

原始资料没有锁定依赖版本或完整的历史构建环境，本次未杜撰锁文件，也不保证重新生成的 EXE 与存档逐字节相同。此处保留原始构建逻辑，并给出独立环境运行步骤。没有运行历史脚本去修改系统环境或进行真实选课操作。
