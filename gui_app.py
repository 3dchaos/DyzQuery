import os
import threading
import time
import tkinter as tk
try:
    import tkinter.ttk as ttk
    import tkinter.filedialog as filedialog
    import tkinter.messagebox as messagebox
    import tkinter.scrolledtext as scrolledtext
except ImportError:
    from tkinter import ttk, filedialog, messagebox, scrolledtext
import webbrowser
import re
from data_manager import GameDataManager
from drop_rate_database import DropRateDatabase
from web_app import app, set_global_db_manager, set_global_drop_rate_db
from globalVars import get_version, get_software_name, get_default_port, get_error_message, get_success_message, GUI_CONFIG, GUI_FONTS

class GameDataGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title(GUI_CONFIG["TITLE"])
        self.root.geometry(f"{GUI_CONFIG['DEFAULT_WIDTH']}x{GUI_CONFIG['DEFAULT_HEIGHT']}")
        self.root.resizable(True, True)
        
        # 设置窗口图标
        try:
            if os.path.exists(GUI_CONFIG["ICON_FILE"]):
                self.root.iconbitmap(GUI_CONFIG["ICON_FILE"])
        except:
            pass  # 如果图标设置失败，继续运行
        
        self.server_root_dir = ""
        self.port = get_default_port()
        self.db_manager = None
        self.drop_rate_db = None
        self.server_thread = None
        self.server_running = False
        
        # 绑定窗口关闭事件
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        self.setup_ui()
    
    def setup_ui(self):
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 配置网格权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # 标题和版本号
        title_frame = ttk.Frame(main_frame)
        title_frame.grid(row=0, column=0, columnspan=2, pady=(0, 20))
        
        title_label = ttk.Label(title_frame, text=get_software_name(), font=GUI_FONTS["TITLE"])
        title_label.pack(side=tk.LEFT)
        
        version_label = ttk.Label(title_frame, text=f" {get_version()}", font=GUI_FONTS["NORMAL"], foreground="gray")
        version_label.pack(side=tk.LEFT, padx=(5, 0))
        
        # 服务端根目录选择
        ttk.Label(main_frame, text="服务端根目录:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.dir_var = tk.StringVar()
        dir_entry = ttk.Entry(main_frame, textvariable=self.dir_var, width=50)
        dir_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(10, 5), pady=5)
        ttk.Button(main_frame, text="浏览", command=self.browse_directory).grid(row=1, column=2, padx=(5, 0), pady=5)
        
        # 服务端名称显示
        ttk.Label(main_frame, text="服务端名称:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.server_name_var = tk.StringVar(value="服务端名称: 请先选择目录")
        server_name_label = ttk.Label(main_frame, textvariable=self.server_name_var, foreground="blue")
        server_name_label.grid(row=2, column=1, sticky=tk.W, padx=(10, 0), pady=5)
        
        # 端口设置
        ttk.Label(main_frame, text="端口号:").grid(row=3, column=0, sticky=tk.W, pady=5)
        self.port_var = tk.StringVar(value=str(get_default_port()))
        port_entry = ttk.Entry(main_frame, textvariable=self.port_var, width=10)
        port_entry.grid(row=3, column=1, sticky=tk.W, padx=(10, 0), pady=5)
        
        # 按钮框架
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=4, column=0, columnspan=2, pady=20)
        
        self.init_button = ttk.Button(button_frame, text="初始化数据", command=self.initialize_data)
        self.init_button.pack(side=tk.LEFT, padx=5)
        
        self.start_button = ttk.Button(button_frame, text="启动服务器", command=self.start_server, state=tk.DISABLED)
        self.start_button.pack(side=tk.LEFT, padx=5)
        
        self.stop_button = ttk.Button(button_frame, text="停止服务器", command=self.stop_server, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=5)
        
        self.open_browser_button = ttk.Button(button_frame, text="打开浏览器", command=self.open_browser, state=tk.DISABLED)
        self.open_browser_button.pack(side=tk.LEFT, padx=5)
        
        # 状态显示
        ttk.Label(main_frame, text="状态:").grid(row=6, column=0, sticky=tk.W, pady=(20, 5))
        
        # 日志显示区域
        self.log_text = scrolledtext.ScrolledText(main_frame, height=20, width=80)
        self.log_text.grid(row=7, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        
        # 配置网格权重
        main_frame.rowconfigure(7, weight=1)
        
        # 典狱长封挂插件广告 - 移到右下角
        ad_label = tk.Label(self.root, text="典狱长封挂插件", 
                           fg="black", cursor="hand2", 
                           font=GUI_FONTS["SMALL"])
        ad_label.place(relx=0.98, rely=0.98, anchor="se")
        ad_label.bind("<Button-1>", self.open_dyz_website)
        ad_label.bind("<Enter>", lambda e: ad_label.config(fg="blue"))
        ad_label.bind("<Leave>", lambda e: ad_label.config(fg="black"))
    
    def browse_directory(self):
        directory = filedialog.askdirectory(title="选择服务端根目录")
        if directory:
            self.dir_var.set(directory)
            self.log_message(f"选择目录: {directory}")
            
            # 立即读取服务端名称
            try:
                config_file = os.path.join(directory, "Config.ini")
                if os.path.exists(config_file):
                    server_name = self.read_server_name(config_file)
                    self.server_name_var.set(f"服务端名称: {server_name}")
                else:
                    self.server_name_var.set("服务端名称: 未找到Config.ini文件")
            except Exception as e:
                self.server_name_var.set("服务端名称: 读取失败")
    
    def read_server_name(self, config_file):
        """读取Config.ini中的服务端名称"""
        try:
            with open(config_file, 'r', encoding='gbk') as f:
                content = f.read()
        except UnicodeDecodeError:
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    content = f.read()
            except:
                return "DefaultServer"
        
        # 查找GameName
        match = re.search(r'GameName=([^\r\n]+)', content)
        if match:
            server_name = match.group(1).strip()
            return server_name
        else:
            return "DefaultServer"
    
    def log_message(self, message, level="INFO"):
        """记录日志消息"""
        timestamp = time.strftime('%H:%M:%S')
        level_emoji = {
            "INFO": "ℹ️",
            "SUCCESS": "✅", 
            "WARNING": "⚠️",
            "ERROR": "❌",
            "DEBUG": "🔍"
        }
        emoji = level_emoji.get(level, "ℹ️")
        log_entry = f"{timestamp} {emoji} {message}\n"
        self.log_text.insert(tk.END, log_entry)
        self.log_text.see(tk.END)
        self.root.update()
        
        # 同时输出到控制台
        print(log_entry.strip())
    
    def initialize_data(self):
        if not self.dir_var.get():
            messagebox.showerror("错误", get_error_message("DIRECTORY_NOT_SELECTED"))
            return
        
        self.server_root_dir = self.dir_var.get()
        self.log_message(f"服务端根目录: {self.server_root_dir}", "DEBUG")
        
        try:
            self.port = int(self.port_var.get())
            if self.port < 1 or self.port > 65535:
                raise ValueError("端口号必须在1-65535之间")
            self.log_message(f"端口号: {self.port}", "DEBUG")
        except ValueError as e:
            messagebox.showerror("错误", f"端口号无效: {e}")
            return
        
        self.init_button.config(state=tk.DISABLED)
        self.log_message("开始初始化数据...", "INFO")
        
        # 在新线程中执行初始化
        def init_thread():
            try:
                self.log_message("创建数据管理器...", "DEBUG")
                self.db_manager = GameDataManager(self.server_root_dir, self.port)
                self.log_message(f"数据管理器创建成功: {self.db_manager}", "SUCCESS")
                
                # 初始化新的爆率数据库
                self.log_message("正在初始化爆率数据库...", "INFO")
                self.drop_rate_db = DropRateDatabase(self.server_root_dir)
                self.drop_rate_db.create_database()
                self.log_message("爆率数据库创建成功", "SUCCESS")
                
                # 解析所有爆率文件
                self.log_message("正在解析爆率文件...", "INFO")
                result = self.drop_rate_db.parse_all_monster_drops()
                self.log_message(result, "SUCCESS")
                
                # 强制关闭端口上的进程
                self.log_message(f"检查端口 {self.port} 占用情况...", "DEBUG")
                if self.db_manager.kill_port_process(self.port):
                    self.log_message(f"端口 {self.port} 上的进程已关闭", "WARNING")
                    time.sleep(1)  # 等待进程完全关闭
                
                # 检查端口
                try:
                    import socket
                    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                        s.bind(('localhost', self.port))
                        s.close()
                    self.log_message(f"端口 {self.port} 可用", "SUCCESS")
                except OSError:
                    self.log_message(f"端口 {self.port} 被占用", "ERROR")
                    return
                
                # 初始化数据
                self.log_message("开始初始化数据库...", "INFO")
                success, message = self.db_manager.initialize_data()
                if success:
                    self.log_message("数据初始化成功", "SUCCESS")
                    self.log_message(message, "INFO")
                    self.start_button.config(state=tk.NORMAL)
                else:
                    self.log_message(f"数据初始化失败: {message}", "ERROR")
                    messagebox.showerror("错误", message)
                
            except Exception as e:
                self.log_message(f"初始化失败: {str(e)}", "ERROR")
                import traceback
                self.log_message(f"错误详情: {traceback.format_exc()}", "ERROR")
                messagebox.showerror("错误", f"初始化失败: {str(e)}")
            finally:
                self.init_button.config(state=tk.NORMAL)
        
        threading.Thread(target=init_thread, daemon=True).start()
    
    def start_server(self):
        if not self.db_manager:
            messagebox.showerror("错误", "请先初始化数据")
            return
        
        if self.server_running:
            messagebox.showinfo("提示", "服务器已在运行")
            return
        
        # 重新读取端口号
        try:
            new_port = int(self.port_var.get())
            if new_port < 1 or new_port > 65535:
                raise ValueError("端口号必须在1-65535之间")
            self.port = new_port
            self.log_message(f"使用端口号: {self.port}", "DEBUG")
        except ValueError as e:
            messagebox.showerror("错误", f"端口号无效: {e}")
            return
        
        # 强制关闭端口上的进程
        self.log_message(f"检查端口 {self.port} 占用情况...", "DEBUG")
        if self.db_manager.kill_port_process(self.port):
            self.log_message(f"端口 {self.port} 上的进程已关闭", "WARNING")
            time.sleep(1)  # 等待进程完全关闭
        
        # 检查端口是否被占用
        try:
            import socket
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(('localhost', self.port))
                s.close()
            self.log_message(f"端口 {self.port} 可用", "SUCCESS")
        except OSError:
            self.log_message(f"端口 {self.port} 被占用，无法启动服务器", "ERROR")
            messagebox.showerror("错误", f"端口 {self.port} 被占用，无法启动服务器")
            return
        
        self.server_running = True
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.open_browser_button.config(state=tk.NORMAL)
        
        # 设置全局数据库管理器
        self.log_message("设置全局数据库管理器...", "DEBUG")
        set_global_db_manager(self.db_manager)
        set_global_drop_rate_db(self.drop_rate_db)
        self.log_message("全局数据库管理器设置完成", "SUCCESS")
        
        # 获取外网IP
        self.log_message("获取外网IP地址...", "DEBUG")
        public_ip = self.db_manager.get_public_ip()
        self.log_message(f"外网IP: {public_ip}", "INFO")
        
        self.log_message(f"启动Web服务器在端口 {self.port}", "SUCCESS")
        self.log_message(f"本地访问: http://localhost:{self.port}", "INFO")
        self.log_message(f"外网访问: http://{public_ip}:{self.port}", "INFO")
        
        # 在新线程中启动Flask服务器
        def server_thread():
            try:
                self.log_message("Flask服务器启动中...", "INFO")
                app.run(host='0.0.0.0', port=self.port, debug=False, threaded=True)
            except Exception as e:
                self.log_message(f"服务器启动失败: {str(e)}", "ERROR")
                import traceback
                self.log_message(f"错误详情: {traceback.format_exc()}", "ERROR")
                self.server_running = False
                self.start_button.config(state=tk.NORMAL)
                self.stop_button.config(state=tk.DISABLED)
                self.open_browser_button.config(state=tk.DISABLED)
        
        self.server_thread = threading.Thread(target=server_thread, daemon=True)
        self.server_thread.start()
    
    def stop_server(self):
        if not self.server_running:
            return
        
        self.server_running = False
        self.stop_button.config(state=tk.DISABLED)
        self.start_button.config(state=tk.NORMAL)
        self.open_browser_button.config(state=tk.DISABLED)
        
        self.log_message("正在停止服务器...")
        # Flask服务器会在主线程结束时自动停止
    
    def open_browser(self):
        if not self.server_running:
            messagebox.showerror("错误", "服务器未运行")
            return
        
        try:
            # 使用本地IP打开浏览器，但日志显示外网IP
            local_ip = self.db_manager.get_local_ip()
            webbrowser.open(f"http://{local_ip}:{self.port}")
            self.log_message("已打开浏览器")
        except Exception as e:
            self.log_message(f"打开浏览器失败: {str(e)}")
    
    def open_dyz_website(self, event=None):
        """打开典狱长封挂插件网站"""
        try:
            webbrowser.open("https://dyzplugin.win/")
            self.log_message("已打开典狱长封挂插件网站")
        except Exception as e:
            self.log_message(f"打开网站失败: {str(e)}")
    
    def on_closing(self):
        """程序关闭时的清理工作"""
        try:
            if self.server_running:
                self.server_running = False
            
            # 强制关闭端口上的进程
            if self.db_manager:
                self.db_manager.kill_port_process(self.port)
            
        except Exception as e:
            pass
        finally:
            self.root.destroy()
    
    def run(self):
        self.root.mainloop() 