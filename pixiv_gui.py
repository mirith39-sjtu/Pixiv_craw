#!/usr/bin/env python3
"""
Pixiv 爬虫 GUI — tkinter 界面
用法: python pixiv_gui.py
"""

import os
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

# 把当前目录加入路径，确保能导入 pixiv_scraper
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixiv_scraper as scraper

# ============================================================
# 界面布局
# ============================================================

class PixivGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Pixiv Scraper")
        self.root.geometry("750x700")
        self.root.minsize(650, 600)

        # 样式
        style = ttk.Style()
        style.theme_use("clam")

        # 主框架
        main_frame = ttk.Frame(root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # ---- 配置区 ----
        config_frame = ttk.LabelFrame(main_frame, text="爬取配置", padding=10)
        config_frame.pack(fill=tk.X, pady=(0, 10))

        # Row 0: 搜索标签 + 排序
        row0 = ttk.Frame(config_frame)
        row0.pack(fill=tk.X, pady=2)
        ttk.Label(row0, text="搜索标签:", width=10).pack(side=tk.LEFT)
        self.tag_var = tk.StringVar(value=scraper.CONFIG.get("tag", ""))
        ttk.Entry(row0, textvariable=self.tag_var, width=30).pack(side=tk.LEFT, padx=5)
        ttk.Label(row0, text="排序:", width=6).pack(side=tk.LEFT, padx=(15, 0))
        self.order_var = tk.StringVar(value=scraper.CONFIG.get("order", "popular_d"))
        order_cb = ttk.Combobox(row0, textvariable=self.order_var, width=14, state="readonly",
                                values=["popular_d", "date_d", "popular_male_d", "popular_female_d"])
        order_cb.pack(side=tk.LEFT, padx=5)

        # Row 1: 下载数量 + 最低点赞
        row1 = ttk.Frame(config_frame)
        row1.pack(fill=tk.X, pady=2)
        ttk.Label(row1, text="下载数量:", width=10).pack(side=tk.LEFT)
        self.max_var = tk.IntVar(value=scraper.CONFIG.get("max_images", 60))
        ttk.Spinbox(row1, from_=1, to=9999, textvariable=self.max_var, width=8).pack(side=tk.LEFT, padx=5)
        ttk.Label(row1, text="最低点赞:", width=10).pack(side=tk.LEFT, padx=(15, 0))
        self.likes_var = tk.IntVar(value=scraper.CONFIG.get("min_likes", 50))
        ttk.Spinbox(row1, from_=0, to=999999, textvariable=self.likes_var, width=8).pack(side=tk.LEFT, padx=5)

        # Row 2: 下载目录
        row2 = ttk.Frame(config_frame)
        row2.pack(fill=tk.X, pady=2)
        ttk.Label(row2, text="下载目录:", width=10).pack(side=tk.LEFT)
        self.dir_var = tk.StringVar(value=scraper.CONFIG.get("download_dir", ""))
        ttk.Entry(row2, textvariable=self.dir_var, width=55).pack(side=tk.LEFT, padx=5)
        ttk.Button(row2, text="浏览...", command=self._browse_dir, width=7).pack(side=tk.LEFT)

        # Row 3: 复选框
        row3 = ttk.Frame(config_frame)
        row3.pack(fill=tk.X, pady=4)
        self.filter_ai_var = tk.BooleanVar(value=scraper.CONFIG.get("filter_ai", True))
        ttk.Checkbutton(row3, text="过滤AI", variable=self.filter_ai_var).pack(side=tk.LEFT, padx=5)
        self.sep_r18_var = tk.BooleanVar(value=scraper.CONFIG.get("separate_r18", True))
        ttk.Checkbutton(row3, text="R18分文件夹", variable=self.sep_r18_var).pack(side=tk.LEFT, padx=5)
        self.include_r18_var = tk.BooleanVar(value=scraper.CONFIG.get("include_r18", True))
        ttk.Checkbutton(row3, text="包含R18", variable=self.include_r18_var).pack(side=tk.LEFT, padx=5)
        self.show_browser_var = tk.BooleanVar(value=scraper.CONFIG.get("show_browser", True))
        ttk.Checkbutton(row3, text="显示浏览器", variable=self.show_browser_var).pack(side=tk.LEFT, padx=5)

        # Row 4: 标签分类
        row4 = ttk.Frame(config_frame)
        row4.pack(fill=tk.X, pady=2)
        self.org_tags_var = tk.BooleanVar(value=bool(scraper.CONFIG.get("organize_by_tags", True)))
        ttk.Checkbutton(row4, text="按标签分文件夹", variable=self.org_tags_var).pack(side=tk.LEFT, padx=5)
        ttk.Label(row4, text="指定标签(逗号分隔，留空=自动):", width=28).pack(side=tk.LEFT)
        default_tags = scraper.CONFIG.get("organize_by_tags", "")
        if isinstance(default_tags, list):
            default_tags = ", ".join(default_tags)
        elif default_tags is True:
            default_tags = ""
        self.org_tags_list_var = tk.StringVar(value=default_tags if isinstance(default_tags, str) else "")
        ttk.Entry(row4, textvariable=self.org_tags_list_var, width=25).pack(side=tk.LEFT, padx=5)

        # ---- 按钮区 ----
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=(0, 10))
        self.run_btn = ttk.Button(btn_frame, text="▶  开始爬取", command=self._start)
        self.run_btn.pack(side=tk.LEFT, padx=5)
        self.stop_btn = ttk.Button(btn_frame, text="■  停止", command=self._stop, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        self.status_var = tk.StringVar(value="就绪")
        self.status_label = ttk.Label(btn_frame, textvariable=self.status_var, foreground="gray")
        self.status_label.pack(side=tk.RIGHT, padx=10)

        # ---- 日志输出 ----
        log_frame = ttk.LabelFrame(main_frame, text="运行日志", padding=5)
        log_frame.pack(fill=tk.BOTH, expand=True)
        self.log_text = tk.Text(log_frame, wrap=tk.WORD, font=("Consolas", 9),
                                bg="#1e1e1e", fg="#d4d4d4", insertbackground="white")
        log_scroll = ttk.Scrollbar(log_frame, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scroll.set)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        log_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # 右键菜单
        self._setup_context_menu()

        self._thread = None

    def _setup_context_menu(self):
        menu = tk.Menu(self.log_text, tearoff=0)
        menu.add_command(label="清空日志", command=self._clear_log)
        menu.add_command(label="复制全部", command=self._copy_all)
        self.log_text.bind("<Button-3>", lambda e: menu.post(e.x_root, e.y_root))

    def _clear_log(self):
        self.log_text.delete("1.0", tk.END)

    def _copy_all(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(self.log_text.get("1.0", tk.END).strip())

    def _browse_dir(self):
        d = filedialog.askdirectory(title="选择下载目录")
        if d:
            self.dir_var.set(d)

    def _log_to_gui(self, msg):
        """线程安全的 GUI 日志追加"""
        def _append():
            self.log_text.insert(tk.END, msg + "\n")
            self.log_text.see(tk.END)
        self.root.after(0, _append)

    def _set_status(self, text, color="gray"):
        def _set():
            self.status_var.set(text)
            self.status_label.configure(foreground=color)
        self.root.after(0, _set)

    def _build_config(self):
        """从 GUI 控件构建配置 dict"""
        org_tags_raw = self.org_tags_list_var.get().strip()
        if org_tags_raw:
            org_tags = [t.strip() for t in org_tags_raw.split(",") if t.strip()]
        else:
            org_tags = self.org_tags_var.get()  # True/False，按是否勾选

        return {
            "tag": self.tag_var.get().strip(),
            "order": self.order_var.get(),
            "max_images": self.max_var.get(),
            "download_dir": self.dir_var.get().strip(),
            "min_likes": self.likes_var.get(),
            "filter_ai": self.filter_ai_var.get(),
            "separate_r18": self.sep_r18_var.get(),
            "include_r18": self.include_r18_var.get(),
            "show_browser": self.show_browser_var.get(),
            "organize_by_tags": org_tags,
        }

    def _start(self):
        config = self._build_config()

        # 基本校验
        if not config["tag"]:
            messagebox.showwarning("提示", "请输入搜索标签")
            return
        if not config["download_dir"]:
            messagebox.showwarning("提示", "请选择下载目录")
            return

        # 禁止重复运行
        if self._thread and self._thread.is_alive():
            messagebox.showinfo("提示", "爬虫正在运行中")
            return

        self._clear_log()
        self._log_to_gui("[*] 正在启动…")

        self.run_btn.configure(state=tk.DISABLED)
        self.stop_btn.configure(state=tk.NORMAL)
        self._set_status("运行中…", "green")

        def runner():
            result = scraper.run_scraper(
                config_override=config,
                log_callback=self._log_to_gui,
            )
            if result.get("ok"):
                self._set_status(f"完成 — 下载 {result.get('downloaded', 0)} 个作品", "blue")
            else:
                self._set_status(f"终止 — {result.get('reason', '未知错误')}", "red")

            # 恢复按钮
            def _done():
                self.run_btn.configure(state=tk.NORMAL)
                self.stop_btn.configure(state=tk.DISABLED)
            self.root.after(0, _done)

        self._thread = threading.Thread(target=runner, daemon=True)
        self._thread.start()

    def _stop(self):
        scraper.stop_scraper()
        self._set_status("正在停止…", "orange")
        self.stop_btn.configure(state=tk.DISABLED)
        self._log_to_gui("[!] 已请求停止 (等待当前步骤完成)")

    def on_close(self):
        """窗口关闭时确保停止爬虫"""
        scraper.stop_scraper()
        self.root.destroy()


# ============================================================
# 入口
# ============================================================

def main():
    root = tk.Tk()
    app = PixivGUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()


if __name__ == "__main__":
    main()
