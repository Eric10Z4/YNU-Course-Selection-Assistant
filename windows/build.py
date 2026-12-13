"""Build Windows x64 desktop releases with Python 3.12.

python build.py                 create/reuse a private environment and install pinned packages
python build.py --use-current   use already installed packages, without invoking pip

All generated files stay under .build_venv, build, or dist.
"""
import argparse
import ast
import hashlib
from importlib import metadata
import json
import marshal
import os
from pathlib import Path
import platform
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parent
PINS = ROOT / "requirements-build.txt"
WORK = ROOT / "build"
DIST = ROOT / "dist"
MODULES = ("qiangke_web", "desktop_support", "lite_ocr")
UI_FILES = ("desktop_ui.css", "desktop_ui.js", "desktop_guide.css", "desktop_guide.js")
ORIGINAL = {
    "background.jpg": "39ce2f87130871bd6832ab6b5c71201d98da3bc44dc0400983d2eea3a5f63833",
    "logo.png": "847bbc5932d515d5405efa9a7aea74297308c5864cbe72e843f725e8b2515a44",
    "ocr_model.onnx": "b8f2ad9cbc1f2e3922a6cb9459e30824e7e2467f3fb4fd61420640e34ea0bf68",
    "ocr_charset.json": "342d871c34fd467420cd39b58a4624b505da53114e77a69b43b48b8a3ee1b24d",
}
EXCLUDE = (
    "webview.platforms.android", "webview.platforms.cocoa", "webview.platforms.gtk",
    "webview.platforms.qt", "webview.platforms.cef", "tkinter", "PyQt5", "PyQt6",
    "PySide2", "PySide6", "wx", "torch", "tensorflow", "scipy", "pandas", "matplotlib",
    "IPython", "jupyter", "notebook", "sympy", "numba", "cv2", "ddddocr", "sklearn",
    "PIL._avif", "PIL.AvifImagePlugin", "lxml.objectify", "bs4", "jinja2", "yaml",
    "numpy.f2py", "numpy.testing", "numpy.tests", "numpy.distutils", "pytest",
    "onnxruntime.transformers", "onnxruntime.quantization", "onnxruntime.training",
    "onnxruntime.tools", "tests", "mock_site", "mock_mail", "repair_checks", "verify_runtime",
)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source_version(entry):
    versions = [node.value.value for node in entry.body
                if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant)
                and any(isinstance(t, ast.Name) and t.id == "WINDOWS_VERSION" for t in node.targets)]
    if len(versions) != 1 or not isinstance(versions[0], str):
        raise ValueError("请在 qiangke_web.py 中定义唯一的 WINDOWS_VERSION 版本字符串。")
    return versions[0]


def version_file(name, version):
    parts = tuple(map(int, version.split("."))) + (0,)
    fields = {
        "FileDescription": "YNU 选课助手", "FileVersion": version,
        "ProductName": "YNU Course Selection Assistant", "ProductVersion": version,
        "InternalName": "QiangKeWeb", "OriginalFilename": name + ".exe",
    }
    strings = ", ".join(f"StringStruct({k!r}, {v!r})" for k, v in fields.items())
    file = WORK / "version.txt"
    file.write_text(f"""VSVersionInfo(
      ffi=FixedFileInfo(filevers={parts}, prodvers={parts}, mask=0x3f, flags=0,
                        OS=0x40004, fileType=1, subtype=0, date=(0,0)),
      kids=[StringFileInfo([StringTable('080404B0', [{strings}])]),
            VarFileInfo([VarStruct('Translation', [2052, 1200])])])""", encoding="utf-8")
    return file


def installed():
    versions = {}
    for spec in PINS.read_text(encoding="utf-8").splitlines():
        if not spec or spec.startswith("#"):
            continue
        name, version = spec.split("==")
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            raise SystemExit(f"缺少 {name}。请用 Python 3.12 x64 运行 python build.py 自动创建独立环境。")
        if versions[name] != version:
            print(f"当前 {name} 版本为 {versions[name]}，构建基准为 {version}。", flush=True)
    return versions


def verify(exe, sources, assets, version):
    """Reject stale or incomplete archives before reporting a release."""
    import pefile
    from PyInstaller.archive.readers import CArchiveReader

    with pefile.PE(str(exe)) as pe:
        if pe.FILE_HEADER.Machine != 0x8664 or pe.OPTIONAL_HEADER.Subsystem != 2:
            raise ValueError("需要 Windows x64 图形界面成品")
        info = pe.VS_FIXEDFILEINFO[0]
        actual = (info.FileVersionMS >> 16, info.FileVersionMS & 65535,
                  info.FileVersionLS >> 16, info.FileVersionLS & 65535)
        if actual != tuple(map(int, version.split("."))) + (0,) or info.FileFlags & 1:
            raise ValueError("成品版本或调试标记不正确")
    archive = CArchiveReader(str(exe))
    pyz = archive.open_embedded_archive(next(k for k in archive.toc if k.endswith(".pyz")))
    for module, raw in sources.items():
        code = (marshal.loads(archive.extract(module)) if module == "qiangke_web"
                else pyz.extract(module))
        if code is None or compile(raw, code.co_filename, "exec", dont_inherit=True, optimize=0) != code:
            raise ValueError(f"源码与成品不符：{module}")
    for asset, expected in assets.items():
        if sha(archive.extract(asset)) != expected:
            raise ValueError(f"资源不匹配：{asset}")
    modules = set(pyz.toc)
    required = {"webview", "webview.platforms.edgechromium", "webview.platforms.winforms",
                "pythonnet", "clr_loader", "requests", "requests.adapters", "urllib3.util.retry",
                "yagmail", "yagmail.sender", "yagmail.message", "premailer", "smtplib",
                "numpy", "PIL.Image", "onnxruntime", "certifi"}
    if required - modules:
        raise ValueError(f"缺少模块：{sorted(required - modules)}")
    for lib in ("webview/lib/runtimes/win-x64/native/WebView2Loader.dll",
                "webview/lib/Microsoft.Web.WebView2.Core.dll",
                "webview/lib/Microsoft.Web.WebView2.WinForms.dll", "webview/js/api.js",
                "pythonnet/runtime/Python.Runtime.dll", "clr_loader/ffi/dlls/amd64/ClrLoader.dll",
                "onnxruntime/capi/onnxruntime_pybind11_state.pyd", "certifi/cacert.pem"):
        if str(Path(lib)) not in archive.toc:
            raise ValueError(f"缺少程序依赖：{lib}")
    forbidden = {"mock_site", "mock_mail", "repair_checks", "verify_runtime", "test_site", "test_mail"}
    for path in archive.toc:
        file = Path(path).name.lower()
        if (file.startswith(("qiangke_config", ".env", ".yagmail", "cookie")) or
                file.endswith((".log", ".har", ".key", ".pfx", ".p12")) or file == "config.json"):
            raise ValueError(f"发现不应分发的用户文件：{file}")
    if forbidden.intersection(modules | set(archive.toc)):
        raise ValueError("成品包含测试模块")


def build(version):
    sources = {key: (ROOT / f"{key}.py").read_bytes() for key in MODULES}
    entry = ast.parse(sources["qiangke_web"])
    if version != source_version(entry):
        raise ValueError("版本号与 qiangke_web.py 中的 WINDOWS_VERSION 不一致。")
    dependencies = installed()
    name = f"QiangKeWeb-v{version}-windows"
    assets = {key: sha((ROOT / key).read_bytes()) for key in (*ORIGINAL, *UI_FILES)}
    for key, expected in ORIGINAL.items():
        if assets[key] != expected:
            raise ValueError(f"原始资源校验失败：{key}")
    for node in ast.walk(entry):
        if isinstance(node, ast.keyword) and node.arg == "debug" and not (
                isinstance(node.value, ast.Constant) and node.value.value is False):
            raise ValueError("正式版不能开启调试")
        if isinstance(node, ast.Constant) and node.value in ("--self-test", "--gui-smoke-test"):
            raise ValueError("正式入口不应包含自测开关")
    WORK.mkdir(exist_ok=True)
    DIST.mkdir(exist_ok=True)
    icon = WORK / "logo.ico"
    from PIL import Image
    with Image.open(ROOT / "logo.png") as image:
        image.save(icon, format="ICO", sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)])
    args = [
        sys.executable, "-B", "-m", "PyInstaller", "--noconfirm", "--clean", "--noupx",
        "--onefile", "--windowed", "--name", name, "--icon", str(icon),
        "--version-file", str(version_file(name, version)), "--distpath", str(DIST),
        "--workpath", str(WORK / "obj"), "--specpath", str(WORK), "--log-level", "WARN",
        "--hidden-import", "webview.platforms.edgechromium",
    ]
    for asset in assets:
        args.extend(["--add-data", str(ROOT / asset) + os.pathsep + "."])
    for module in EXCLUDE:
        args.extend(["--exclude-module", module])
    args.append(str(ROOT / "qiangke_web.py"))
    env = dict(os.environ, PYINSTALLER_CONFIG_DIR=str(WORK / "cache"), PYTHONHASHSEED="0",
               PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
    subprocess.run(args, cwd=WORK, env=env, check=True)
    exe = DIST / (name + ".exe")
    verify(exe, sources, assets, version)
    report = {
        "version": version, "platform": "windows-x64", "python": platform.python_version(),
        "file": exe.name, "sha256": sha(exe.read_bytes()), "bytes": exe.stat().st_size,
        "modules": {name: sha(data) for name, data in sources.items()}, "resources": assets,
        "dependencies": dependencies, "archive_verified": True,
    }
    (DIST / "build-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"已验证 {exe.name}  {report['bytes']:,} bytes  SHA-256 {report['sha256']}")


def main():
    version = source_version(ast.parse((ROOT / "qiangke_web.py").read_bytes()))
    parser = argparse.ArgumentParser(description="构建 Windows x64 版，默认使用独立环境。")
    parser.add_argument("--version", default=version, help="校验入口版本，默认 %(default)s")
    parser.add_argument("--use-current", action="store_true", help="使用当前 Python 环境，不安装依赖")
    args = parser.parse_args()
    if sys.platform != "win32" or platform.machine().upper() != "AMD64" or sys.maxsize <= 2**32:
        parser.error("请使用 Windows x64 和 64 位 Python。")
    if not re.fullmatch(r"[0-9]{1,4}\.[0-9]{1,4}\.[0-9]{1,4}", args.version):
        parser.error("版本号应为三段数字，如 2.5.0。")
    if args.version != version:
        parser.error(f"--version 必须与 qiangke_web.py 的 WINDOWS_VERSION ({version}) 一致。")
    if args.use_current:
        build(args.version)
        return
    if sys.version_info[:2] != (3, 12):
        parser.error("固定版本依赖使用 Python 3.12 x64。可运行 py -3.12 build.py。")
    env = ROOT / ".build_venv"
    python = env / "Scripts" / "python.exe"
    if not python.exists():
        subprocess.run([sys.executable, "-m", "venv", str(env)], check=True)
    print("正在独立环境中安装打包依赖。首次安装需要联网或本地 pip 软件包源。", flush=True)
    try:
        subprocess.run([str(python), "-m", "pip", "install", "-r", str(PINS)], check=True)
    except subprocess.CalledProcessError:
        raise SystemExit("安装失败。请检查 pip 软件包源，并确认 .build_venv 使用 Python 3.12 x64。")
    subprocess.run([str(python), "-B", str(Path(__file__).resolve()), "--use-current",
                    "--version", args.version], check=True)


if __name__ == "__main__":
    main()
