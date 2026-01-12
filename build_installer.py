#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
典狱长数据查询系统 - 构建工具
生成可执行文件
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

class ExecutableBuilder:
    def __init__(self):
        self.project_name = "典狱长数据查询系统"
        self.version = "1.2"
        self.author = "典狱长"
        self.description = "游戏数据查询系统 - 支持怪物爆率查询、物品掉落查询等功能"
        
        # 项目文件列表
        self.project_files = [
            "main.py",
            "gui_app.py", 
            "web_app.py",
            "data_manager.py",
            "drop_rate_parser.py",
            "drop_rate_database.py",
            "drop_rate_calculator.py",
            "txt_reader.py",
            "globalVars.py",
            "requirements.txt",
            "README.md",
            "LICENSE",
            "dyzchaxun.ico"
        ]
        
        # 数据目录
        self.data_dirs = [
            "测试服务端目录"
        ]

    def check_requirements(self):
        """检查构建环境"""
        print("🔍 检查构建环境...")
        
        # 检查Python版本
        python_version = sys.version_info
        if python_version.major < 3 or (python_version.major == 3 and python_version.minor < 7):
            print("❌ 需要Python 3.7或更高版本")
            return False
        
        print(f"✅ Python版本: {python_version.major}.{python_version.minor}.{python_version.micro}")
        
        # 检查必要文件
        missing_files = []
        for file in self.project_files:
            if not os.path.exists(file):
                missing_files.append(file)
        
        if missing_files:
            print(f"❌ 缺少必要文件: {', '.join(missing_files)}")
            return False
        
        print("✅ 所有项目文件检查通过")
        return True

    def install_dependencies(self):
        """安装构建依赖"""
        print("📦 安装构建依赖...")
        
        dependencies = [
            "pyinstaller>=5.0",
            "requests>=2.31.0",
            "flask>=2.3.3"
        ]
        
        for dep in dependencies:
            try:
                print(f"安装 {dep}...")
                subprocess.check_call([sys.executable, "-m", "pip", "install", dep])
                print(f"✅ {dep} 安装成功")
            except subprocess.CalledProcessError:
                print(f"❌ {dep} 安装失败")
                return False
        
        return True

    def create_spec_file(self):
        """创建PyInstaller配置文件"""
        print("📝 创建配置文件...")
        
        # 基础配置
        spec_content = f'''# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('dyzchaxun.ico', '.'),
        ('sqlite3.dll', '.'),
        ('测试服务端目录', '测试服务端目录'),
    ],
    hiddenimports=[
        'flask',
        'flask.json',
        'werkzeug',
        'jinja2',
        'markupsafe',
        'itsdangerous',
        'click',
        'blinker',
        'requests',
        'urllib3',
        'certifi',
        'charset_normalizer',
        'idna',
        'tkinter',
        'tkinter.ttk',
        'tkinter.filedialog',
        'tkinter.messagebox',
        'tkinter.scrolledtext',
        'webbrowser',
        'threading',
        'socket',
        'sqlite3',
        'os',
        're',
        'time',
        'math',
        'typing',
        'drop_rate_parser',
        'drop_rate_database',
        'drop_rate_calculator',
        'txt_reader',
        'data_manager',
        'gui_app',
        'web_app',
        'globalVars',
    ],
    hookspath=[],
    hooksconfig={{}},
    runtime_hooks=[],
    excludes=[
        'matplotlib',
        'numpy',
        'pandas',
        'scipy',
        'PIL',
        'cv2',
        'torch',
        'tensorflow',
        'jupyter',
        'notebook',
        'IPython',
        'ipykernel',
        'zmq',
        'tornado',
        'prometheus_client',
        'pytest',
        'pytest_',
        'sphinx',
        'docutils',
        'babel',
        'alabaster',
        'snowballstemmer',
        'imagesize',
        'packaging',
        'pyparsing',
        'six',
        'setuptools',
        'pkg_resources',
        'distutils',
        'email',
        'html',
        'http',
        'xml',
        'xmlrpc',
        'unittest',
        'test',
        'doctest',
        'pdb',
        'profile',
        'pstats',
        'cProfile',
        'trace',
        'pydoc',
        'pydoc_data',
        'lib2to3',
        'tkinter.test',
        'tkinter.tix',
        'tkinter.ttk',
        'tkinter.turtle',
        'tkinter.colorchooser',
        'tkinter.commondialog',
        'tkinter.dnd',
        'tkinter.font',
        'tkinter.messagebox',
        'tkinter.scrolledtext',
        'tkinter.simpledialog',
        'tkinter.tix',
        'tkinter.ttk',
        'tkinter.turtle',
        'tkinter.colorchooser',
        'tkinter.commondialog',
        'tkinter.dnd',
        'tkinter.font',
        'tkinter.messagebox',
        'tkinter.scrolledtext',
        'tkinter.simpledialog',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='{self.project_name}',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='dyzchaxun.ico',
)
'''
        
        spec_filename = f"{self.project_name}.spec"
        with open(spec_filename, 'w', encoding='utf-8') as f:
            f.write(spec_content)
        
        print(f"✅ 配置文件创建成功: {spec_filename}")
        return spec_filename

    def build_executable(self):
        """构建可执行文件"""
        print("🚀 开始构建可执行文件...")
        
        # 创建spec文件
        spec_file = self.create_spec_file()
        
        try:
            # 构建exe
            print("📦 正在构建，请稍候...")
            print("⏳ 构建过程可能需要几分钟，请耐心等待...")
            
            subprocess.check_call([
                sys.executable, "-m", "PyInstaller",
                "--clean",
                "--noconfirm",
                spec_file
            ])
            
            print("✅ 可执行文件构建成功！")
            
            # 检查输出文件
            exe_path = f"dist/{self.project_name}.exe"
            if os.path.exists(exe_path):
                file_size = os.path.getsize(exe_path) / (1024 * 1024)  # MB
                print(f"📊 文件大小: {file_size:.1f} MB")
                print(f"📁 输出位置: {exe_path}")
                return True
            else:
                print("❌ 构建失败：未找到输出文件")
                return False
                
        except subprocess.CalledProcessError as e:
            print(f"❌ 构建失败: {e}")
            return False
        finally:
            # 清理spec文件
            if os.path.exists(spec_file):
                os.remove(spec_file)

    def clean_build_files(self):
        """清理构建文件"""
        print("🧹 清理构建文件...")
        
        # 删除构建目录
        dirs_to_clean = ['build', '__pycache__']
        for dir_name in dirs_to_clean:
            if os.path.exists(dir_name):
                shutil.rmtree(dir_name)
                print(f"🗑️ 删除目录: {dir_name}")
        
        # 删除spec文件
        spec_files = [f for f in os.listdir('.') if f.endswith('.spec')]
        for spec_file in spec_files:
            os.remove(spec_file)
            print(f"🗑️ 删除文件: {spec_file}")

    def build(self):
        """构建可执行文件"""
        print("=" * 60)
        print(f"{self.project_name} - 构建工具")
        print("=" * 60)
        
        # 检查环境
        if not self.check_requirements():
            return False
        
        # 安装依赖
        if not self.install_dependencies():
            return False
        
        # 清理旧文件
        self.clean_build_files()
        
        # 构建可执行文件
        print("\n" + "=" * 40)
        print("构建可执行文件")
        print("=" * 40)
        if not self.build_executable():
            print("❌ 构建失败")
            return False
        
        # 清理构建文件
        self.clean_build_files()
        
        print("\n🎉 构建成功！")
        print("📋 输出文件:")
        print(f"  📦 dist/{self.project_name}.exe - 可执行文件")
        print("\n🚀 使用说明:")
        print("1. 双击运行可执行文件")
        print("2. 程序会自动启动GUI界面")
        print("3. 无需安装Python环境")
        
        return True

def main():
    """主函数"""
    builder = ExecutableBuilder()
    builder.build()

if __name__ == "__main__":
    main() 