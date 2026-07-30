# -*- mode: python ; coding: utf-8 -*-

import os, sys
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules, collect_data_files

PROJECT_DIR = Path("E:/opencode_视频十问")
SITE_PACKAGES = Path("C:/Users/jiqixi/AppData/Roaming/Python/Python314/site-packages")

added_files = [
    ("main_app.py", "."),
    (".env", "."),
    ("app", "app"),
    ("services", "services"),
    (str(SITE_PACKAGES / "streamlit-1.56.0.dist-info"), "streamlit-1.56.0.dist-info"),
    (str(SITE_PACKAGES / "streamlit/static"), "streamlit/static"),
    (str(SITE_PACKAGES / "imageio_ffmpeg/binaries"), "imageio_ffmpeg/binaries"),
]

hidden_imports = [
    "openai",
    "pydantic",
    "pydantic.deprecated.decorator",
    "pydantic.deprecated.config",
    "pydantic.deprecated.tools",
    "python_dotenv",
    "urllib3",
    "certifi",
    "charset_normalizer",
    "idna",
    "requests",
    "httpx",
    "httpcore",
    "anyio",
    "blinker",
    "cachetools",
    "tenacity",
    "toml",
    "packaging",
    "pydeck",
    "pillow",
    "protobuf",
    "jsonschema",
    "narwhals",
    "referencing",
    "rpds",
    "markdown",
    "markdown_it",
    "mdurl",
    "rich",
    "click",
    "gitpython",
    "smmap",
    "jiter",
    "sniffio",
    "tqdm",
    "distro",
    "yt_dlp",
    "yt_dlp.extractor",
    "yt_dlp.downloader",
]

hidden_imports += collect_submodules("streamlit")
hidden_imports += collect_submodules("tornado")
hidden_imports += collect_submodules("altair")
hidden_imports += collect_submodules("sqlalchemy")
hidden_imports += collect_submodules("watchdog")
hidden_imports += collect_submodules("pyarrow")
hidden_imports += collect_submodules("numpy")
hidden_imports += collect_submodules("pandas")
hidden_imports += collect_submodules("whisper")
hidden_imports += collect_submodules("torch")
hidden_imports += collect_submodules("imageio_ffmpeg")

a = Analysis(
    ["build_entry.py"],
    pathex=[str(PROJECT_DIR)],
    binaries=[],
    datas=added_files,
    hiddenimports=hidden_imports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter", "unittest", "xmlrpc",
        "lib2to3",
        "doctest", "pdb", "profile", "cProfile",
        "pkg_resources", "setuptools", "pip",
    ],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="VideoKnowledgeBase",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="VideoKnowledgeBase",
)