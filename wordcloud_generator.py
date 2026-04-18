# -*- coding: utf-8 -*-
"""
词云图生成器 - 功能完善的词云图生成工具
支持自定义形状、多种参数配置、实时预览
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser, simpledialog
from PIL import Image, ImageDraw, ImageTk, ImageFont
import numpy as np
from wordcloud import WordCloud, STOPWORDS
import jieba
import jieba.analyse
import jieba.posseg as pseg
import os
import io
from collections import Counter
import math
import threading
import json
import time

class WordCloudGenerator:
    def __init__(self, root):
        self.root = root
        self.root.title("词云图生成器")
        self.root.geometry("1400x900")
        self.root.minsize(1200, 800)
        self.root.configure(bg='#f5f7fa')
        
        self.current_mask = None
        self.current_mask_name = "矩形"
        self.preview_image = None
        self.generated_wordcloud = None
        self.selected_words = None
        self.word_analysis_data = None
        self.crawler_page = None
        self.crawler_dialog = None
        
        self.setup_styles()
        self.create_widgets()
        self.create_default_masks()
        
    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure('TFrame', background='#f5f7fa')
        style.configure('TLabelframe', background='#f5f7fa', bordercolor='#d1d9e6', relief='solid', borderwidth=1)
        style.configure('TLabelframe.Label', background='#f5f7fa', foreground='#2c3e50')
        style.configure('TLabel', background='#f5f7fa', foreground='#34495e', font=('Microsoft YaHei UI', 9))
        style.configure('TButton', font=('Microsoft YaHei UI', 9), padding=8, background='#3498db', foreground='white')
        style.configure('TRadiobutton', background='#f5f7fa', foreground='#34495e', font=('Microsoft YaHei UI', 9))
        style.configure('TCheckbutton', background='#f5f7fa', foreground='#34495e', font=('Microsoft YaHei UI', 9))
        style.configure('TEntry', fieldbackground='white', bordercolor='#bdc3c7', lightcolor='#3498db')
        style.configure('TCombobox', fieldbackground='white', background='#ecf0f1', arrowcolor='#3498db')
        style.configure('TSpinbox', fieldbackground='white', background='#ecf0f1', arrowcolor='#3498db')
        style.configure('TScale', background='#f5f7fa', troughcolor='#bdc3c7', sliderlength=20)
        style.configure('Vertical.TScrollbar', background='#bdc3c7', troughcolor='#ecf0f1', arrowcolor='#7f8c8d')
        
        style.configure('Title.TLabel', font=('Microsoft YaHei UI', 14, 'bold'), foreground='#2c3e50', background='#f5f7fa')
        style.configure('Section.TLabelframe', background='#f5f7fa', bordercolor='#3498db', relief='solid', borderwidth=2)
        style.configure('Section.TLabelframe.Label', font=('Microsoft YaHei UI', 10, 'bold'), foreground='#2980b9', background='#f5f7fa')
        style.configure('Action.TButton', font=('Microsoft YaHei UI', 11, 'bold'), padding=12, background='#27ae60', foreground='white')
        style.map('Action.TButton', background=[('active', '#2ecc71'), ('pressed', '#1e8449')])
        style.configure('Preview.TButton', font=('Microsoft YaHei UI', 9), padding=6, background='#9b59b6', foreground='white')
        style.map('Preview.TButton', background=[('active', '#8e44ad'), ('pressed', '#6c3483')])
        style.configure('TButton', padding=6, background='#3498db', foreground='white')
        style.map('TButton', background=[('active', '#2980b9'), ('pressed', '#1a5276')])
        
    def create_widgets(self):
        main_container = ttk.Frame(self.root, padding="10")
        main_container.pack(fill=tk.BOTH, expand=True)
        
        left_panel = ttk.Frame(main_container, width=700)
        left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        left_panel.pack_propagate(False)
        
        right_panel = ttk.Frame(main_container)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        self.create_control_panel(left_panel)
        self.create_preview_panel(right_panel)
        
    def create_control_panel(self, parent):
        canvas = tk.Canvas(parent, highlightthickness=0, bg='#f5f7fa')
        v_scrollbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=v_scrollbar.set)
        
        v_scrollbar.pack(side="right", fill="y")
        canvas.pack(side="top", fill="both", expand=True)
        
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1*(e.delta/120)), "units"))
        
        title_label = ttk.Label(scrollable_frame, text="🎨 词云图生成器", style='Title.TLabel')
        title_label.pack(pady=(0, 10), anchor='w')
        
        shape_frame = ttk.LabelFrame(scrollable_frame, text="形状设置", style='Section.TLabelframe', padding="10")
        shape_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(shape_frame, text="选择形状模板:").pack(anchor='w')
        
        shape_list_frame = ttk.Frame(shape_frame)
        shape_list_frame.pack(fill=tk.X, pady=5)
        
        self.shape_var = tk.StringVar(value="矩形")
        self.shape_buttons = {}
        
        shapes = [
            ("矩形", "rectangle"), ("圆形", "circle"), ("心形", "heart"),
            ("星形", "star"), ("云朵", "cloud"), ("菱形", "diamond"),
            ("三角形", "triangle"), ("椭圆", "ellipse")
        ]
        
        for i, (name, key) in enumerate(shapes):
            btn = ttk.Radiobutton(
                shape_list_frame, text=name, value=name, 
                variable=self.shape_var, command=self.on_shape_change
            )
            btn.grid(row=i//4, column=i%4, padx=5, pady=2, sticky='w')
            self.shape_buttons[key] = btn
        
        custom_shape_frame = ttk.Frame(shape_frame)
        custom_shape_frame.pack(fill=tk.X, pady=5)
        
        ttk.Button(custom_shape_frame, text="📁 上传自定义形状图片", 
                  command=self.upload_custom_mask).pack(side=tk.LEFT, padx=(0, 5))
        
        self.custom_mask_label = ttk.Label(custom_shape_frame, text="未选择", foreground="gray")
        self.custom_mask_label.pack(side=tk.LEFT)
        
        text_frame = ttk.LabelFrame(scrollable_frame, text="文本输入", style='Section.TLabelframe', padding="10")
        text_frame.pack(fill=tk.X, pady=5)
        
        text_btn_frame = ttk.Frame(text_frame)
        text_btn_frame.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Button(text_btn_frame, text="📂 从文件导入", 
                  command=self.import_text_file).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(text_btn_frame, text="🗑️ 清空文本", 
                  command=self.clear_text).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(text_btn_frame, text="📊 分析文本", 
                  command=self.analyze_text).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(text_btn_frame, text="🌐 爬取网页", 
                  command=self.show_crawler_dialog).pack(side=tk.LEFT)
        
        self.text_input = tk.Text(text_frame, height=8, wrap=tk.WORD, font=('Microsoft YaHei UI', 10), 
                                   bg='white', fg='#2c3e50', insertbackground='#3498db', 
                                   selectbackground='#3498db', selectforeground='white',
                                   relief='solid', bd=1, padx=8, pady=8)
        self.text_input.pack(fill=tk.X, pady=5)
        self.text_input.insert('1.0', "请在此输入文本内容，或从文件导入...\n\n示例：数据分析 人工智能 机器学习 深度学习 Python 编程 算法 模型 预测 可视化")
        
        scrollbar_text = ttk.Scrollbar(text_frame, orient="vertical", command=self.text_input.yview)
        self.text_input.configure(yscrollcommand=scrollbar_text.set)
        
        self.text_count_var = tk.StringVar(value="字符数: 0 | 行数: 0")
        text_count_label = ttk.Label(text_frame, textvariable=self.text_count_var, foreground="gray", font=('Microsoft YaHei UI', 9))
        text_count_label.pack(anchor='w')
        
        self.text_input.bind('<KeyRelease>', self.update_text_count)
        self.text_input.bind('<FocusIn>', self.update_text_count)
        self.root.after(100, self.update_text_count)
        
        params_frame = ttk.LabelFrame(scrollable_frame, text="基础参数", style='Section.TLabelframe', padding="10")
        params_frame.pack(fill=tk.X, pady=5)
        
        size_frame = ttk.Frame(params_frame)
        size_frame.pack(fill=tk.X, pady=2)
        
        ttk.Label(size_frame, text="图片尺寸:").pack(side=tk.LEFT)
        self.width_var = tk.IntVar(value=800)
        self.height_var = tk.IntVar(value=600)
        
        ttk.Entry(size_frame, textvariable=self.width_var, width=6).pack(side=tk.LEFT, padx=5)
        ttk.Label(size_frame, text="×").pack(side=tk.LEFT)
        ttk.Entry(size_frame, textvariable=self.height_var, width=6).pack(side=tk.LEFT, padx=5)
        ttk.Label(size_frame, text="像素").pack(side=tk.LEFT)
        
        words_frame = ttk.Frame(params_frame)
        words_frame.pack(fill=tk.X, pady=2)
        
        ttk.Label(words_frame, text="最大词数量:").pack(side=tk.LEFT)
        self.max_words_var = tk.IntVar(value=200)
        ttk.Spinbox(words_frame, from_=50, to=500, textvariable=self.max_words_var, width=8).pack(side=tk.LEFT, padx=5)
        
        font_frame = ttk.Frame(params_frame)
        font_frame.pack(fill=tk.X, pady=2)
        
        ttk.Label(font_frame, text="字体大小范围:").pack(side=tk.LEFT)
        self.min_font_var = tk.IntVar(value=10)
        self.max_font_var = tk.IntVar(value=100)
        ttk.Spinbox(font_frame, from_=5, to=50, textvariable=self.min_font_var, width=6).pack(side=tk.LEFT, padx=5)
        ttk.Label(font_frame, text="~").pack(side=tk.LEFT)
        ttk.Spinbox(font_frame, from_=50, to=200, textvariable=self.max_font_var, width=6).pack(side=tk.LEFT, padx=5)
        
        margin_frame = ttk.Frame(params_frame)
        margin_frame.pack(fill=tk.X, pady=2)
        
        ttk.Label(margin_frame, text="词间距:").pack(side=tk.LEFT)
        self.margin_var = tk.IntVar(value=2)
        ttk.Spinbox(margin_frame, from_=1, to=20, textvariable=self.margin_var, width=8).pack(side=tk.LEFT, padx=5)
        
        prefer_frame = ttk.Frame(params_frame)
        prefer_frame.pack(fill=tk.X, pady=2)
        
        self.prefer_horizontal_var = tk.DoubleVar(value=0.9)
        ttk.Label(prefer_frame, text="横向词比例:").pack(side=tk.LEFT)
        ttk.Scale(prefer_frame, from_=0.1, to=1.0, variable=self.prefer_horizontal_var, 
                 orient=tk.HORIZONTAL, length=150).pack(side=tk.LEFT, padx=5)
        ttk.Label(prefer_frame, textvariable=self.prefer_horizontal_var).pack(side=tk.LEFT)
        
        color_frame = ttk.LabelFrame(scrollable_frame, text="颜色设置", style='Section.TLabelframe', padding="10")
        color_frame.pack(fill=tk.X, pady=5)
        
        bg_frame = ttk.Frame(color_frame)
        bg_frame.pack(fill=tk.X, pady=2)
        
        ttk.Label(bg_frame, text="背景颜色:").pack(side=tk.LEFT)
        self.bg_color_var = tk.StringVar(value="#FFFFFF")
        self.bg_color_btn = tk.Button(bg_frame, bg=self.bg_color_var.get(), width=3, 
                                      command=self.choose_bg_color, relief='solid', bd=1)
        self.bg_color_btn.pack(side=tk.LEFT, padx=5)
        
        self.transparent_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(bg_frame, text="透明背景", variable=self.transparent_var).pack(side=tk.LEFT, padx=10)
        
        ttk.Label(color_frame, text="配色方案:").pack(anchor='w', pady=(5, 2))
        
        color_list_frame = ttk.Frame(color_frame)
        color_list_frame.pack(fill=tk.X, pady=2)
        
        self.color_scheme_var = tk.StringVar(value="随机配色")
        color_schemes = ["随机配色", "暖色调", "冷色调", "彩虹色", "森林绿", "海洋蓝", "日落橙", "紫罗兰", "自定义配色"]
        
        for i, scheme in enumerate(color_schemes):
            rb = ttk.Radiobutton(color_list_frame, text=scheme, value=scheme, 
                                variable=self.color_scheme_var, command=self.on_color_scheme_change)
            rb.grid(row=i//3, column=i%3, padx=5, pady=2, sticky='w')
        
        self.custom_color_frame = ttk.Frame(color_frame)
        self.custom_color_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(self.custom_color_frame, text="自定义颜色列表:").pack(side=tk.LEFT)
        self.custom_colors_var = tk.StringVar(value="#FF6B6B,#4ECDC4,#45B7D1,#96CEB4,#FFEAA7")
        ttk.Entry(self.custom_color_frame, textvariable=self.custom_colors_var, width=35).pack(side=tk.LEFT, padx=5)
        
        font_frame = ttk.LabelFrame(scrollable_frame, text="字体设置", style='Section.TLabelframe', padding="10")
        font_frame.pack(fill=tk.X, pady=5)
        
        font_select_frame = ttk.Frame(font_frame)
        font_select_frame.pack(fill=tk.X, pady=2)
        
        ttk.Label(font_select_frame, text="选择字体:").pack(side=tk.LEFT)
        
        self.font_var = tk.StringVar(value="Microsoft YaHei")
        available_fonts = self.get_available_fonts()
        font_combo = ttk.Combobox(font_select_frame, textvariable=self.font_var, 
                                  values=available_fonts, width=25, state='readonly')
        font_combo.pack(side=tk.LEFT, padx=5)
        
        stopwords_frame = ttk.LabelFrame(scrollable_frame, text="停用词设置", style='Section.TLabelframe', padding="10")
        stopwords_frame.pack(fill=tk.X, pady=5)
        
        self.stopwords_var = tk.StringVar(value="的,了,是,在,我,有,和,就,不,人,都,一,一个,上,也,很,到,说,要,去,你,会,着,没有,看,好,自己,这")
        ttk.Label(stopwords_frame, text="停用词(逗号分隔):").pack(anchor='w')
        ttk.Entry(stopwords_frame, textvariable=self.stopwords_var, width=50).pack(fill=tk.X, pady=2)
        
        ttk.Button(stopwords_frame, text="📂 从文件导入停用词", 
                  command=self.import_stopwords_file).pack(anchor='w', pady=5)
        
        action_frame = ttk.Frame(scrollable_frame)
        action_frame.pack(fill=tk.X, pady=15)
        
        generate_btn = ttk.Button(action_frame, text="🎨 生成词云图", style='Action.TButton',
                                  command=self.generate_wordcloud)
        generate_btn.pack(fill=tk.X, pady=5)
        
        save_btn = ttk.Button(action_frame, text="💾 保存图片", style='Action.TButton',
                             command=self.save_wordcloud)
        save_btn.pack(fill=tk.X, pady=5)
        
        high_res_frame = ttk.Frame(action_frame)
        high_res_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(high_res_frame, text="导出分辨率:").pack(side=tk.LEFT)
        self.export_scale_var = tk.StringVar(value="1x")
        ttk.Combobox(high_res_frame, textvariable=self.export_scale_var, 
                    values=["1x", "2x", "3x", "4x"], width=8, state='readonly').pack(side=tk.LEFT, padx=5)
        
    def create_preview_panel(self, parent):
        preview_label = ttk.Label(parent, text="📷 预览区域", style='Title.TLabel')
        preview_label.pack(anchor='w', pady=(0, 10))
        
        preview_toolbar = ttk.Frame(parent)
        preview_toolbar.pack(fill=tk.X, pady=5)
        
        ttk.Button(preview_toolbar, text="🔍 放大", style='Preview.TButton',
                  command=lambda: self.zoom_preview(1.2)).pack(side=tk.LEFT, padx=2)
        ttk.Button(preview_toolbar, text="🔍 缩小", style='Preview.TButton',
                  command=lambda: self.zoom_preview(0.8)).pack(side=tk.LEFT, padx=2)
        ttk.Button(preview_toolbar, text="↺ 重置", style='Preview.TButton',
                  command=self.reset_zoom).pack(side=tk.LEFT, padx=2)
        
        self.zoom_var = tk.DoubleVar(value=1.0)
        
        preview_container = ttk.Frame(parent, relief='solid', borderwidth=1)
        preview_container.pack(fill=tk.BOTH, expand=True)
        
        self.preview_canvas = tk.Canvas(preview_container, bg='#ecf0f1', highlightthickness=0)
        self.preview_canvas.pack(fill=tk.BOTH, expand=True)
        
        self.preview_canvas.bind('<Configure>', self.on_canvas_resize)
        
        self.status_var = tk.StringVar(value="就绪 - 请输入文本并点击生成词云图")
        status_bar = ttk.Label(parent, textvariable=self.status_var, relief='sunken', anchor='w', 
                               font=('Microsoft YaHei UI', 9), foreground='#7f8c8d')
        status_bar.pack(fill=tk.X, pady=(5, 0))
        
    def get_available_fonts(self):
        fonts = [
            "Microsoft YaHei", "SimHei", "SimSun", "KaiTi", "FangSong",
            "Arial", "Times New Roman", "Courier New", "Verdana"
        ]
        return fonts
        
    def create_default_masks(self):
        self.masks = {}
        
        self.masks["矩形"] = None
        
        self.masks["圆形"] = self.create_circle_mask(800, 600)
        self.masks["心形"] = self.create_heart_mask(800, 600)
        self.masks["星形"] = self.create_star_mask(800, 600)
        self.masks["云朵"] = self.create_cloud_mask(800, 600)
        self.masks["菱形"] = self.create_diamond_mask(800, 600)
        self.masks["三角形"] = self.create_triangle_mask(800, 600)
        self.masks["椭圆"] = self.create_ellipse_mask(800, 600)
        
    def create_circle_mask(self, width, height):
        mask = Image.new('L', (width, height), 255)
        draw = ImageDraw.Draw(mask)
        center_x, center_y = width // 2, height // 2
        radius = min(center_x, center_y) - 10
        draw.ellipse([center_x - radius, center_y - radius, 
                     center_x + radius, center_y + radius], fill=0)
        return np.array(mask)
        
    def create_heart_mask(self, width, height):
        mask = Image.new('L', (width, height), 255)
        draw = ImageDraw.Draw(mask)
        
        scale = min(width, height) / 100
        
        points = []
        for i in range(360):
            t = math.radians(i)
            x = 16 * (math.sin(t) ** 3)
            y = -(13 * math.cos(t) - 5 * math.cos(2*t) - 2 * math.cos(3*t) - math.cos(4*t))
            
            px = int(width/2 + x * scale * 2.5)
            py = int(height/2 + y * scale * 2.5)
            points.append((px, py))
        
        draw.polygon(points, fill=0)
        return np.array(mask)
        
    def create_star_mask(self, width, height):
        mask = Image.new('L', (width, height), 255)
        draw = ImageDraw.Draw(mask)
        
        center_x, center_y = width // 2, height // 2
        outer_radius = min(center_x, center_y) - 10
        inner_radius = outer_radius * 0.4
        
        points = []
        for i in range(10):
            angle = math.pi / 2 + i * math.pi / 5
            if i % 2 == 0:
                r = outer_radius
            else:
                r = inner_radius
            x = center_x + r * math.cos(angle)
            y = center_y - r * math.sin(angle)
            points.append((x, y))
        
        draw.polygon(points, fill=0)
        return np.array(mask)
        
    def create_cloud_mask(self, width, height):
        mask = Image.new('L', (width, height), 255)
        draw = ImageDraw.Draw(mask)
        
        center_x, center_y = width // 2, height // 2
        
        circles = [
            (center_x, center_y, min(width, height) // 4),
            (center_x - width//5, center_y, min(width, height) // 6),
            (center_x + width//5, center_y, min(width, height) // 6),
            (center_x - width//3, center_y + height//10, min(width, height) // 7),
            (center_x + width//3, center_y + height//10, min(width, height) // 7),
            (center_x - width//6, center_y - height//8, min(width, height) // 8),
            (center_x + width//6, center_y - height//8, min(width, height) // 8),
        ]
        
        for cx, cy, r in circles:
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=0)
        
        return np.array(mask)
        
    def create_diamond_mask(self, width, height):
        mask = Image.new('L', (width, height), 255)
        draw = ImageDraw.Draw(mask)
        
        center_x, center_y = width // 2, height // 2
        points = [
            (center_x, 10),
            (width - 10, center_y),
            (center_x, height - 10),
            (10, center_y)
        ]
        draw.polygon(points, fill=0)
        return np.array(mask)
        
    def create_triangle_mask(self, width, height):
        mask = Image.new('L', (width, height), 255)
        draw = ImageDraw.Draw(mask)
        
        points = [
            (width // 2, 10),
            (width - 10, height - 10),
            (10, height - 10)
        ]
        draw.polygon(points, fill=0)
        return np.array(mask)
        
    def create_ellipse_mask(self, width, height):
        mask = Image.new('L', (width, height), 255)
        draw = ImageDraw.Draw(mask)
        
        draw.ellipse([50, 50, width - 50, height - 50], fill=0)
        return np.array(mask)
        
    def on_shape_change(self):
        shape_name = self.shape_var.get()
        self.current_mask_name = shape_name
        
        if shape_name in self.masks:
            self.current_mask = self.masks[shape_name]
        
        self.custom_mask_label.config(text="未选择")
        self.status_var.set(f"已选择形状: {shape_name}")
        
    def upload_custom_mask(self):
        file_path = filedialog.askopenfilename(
            title="选择形状图片",
            filetypes=[("图片文件", "*.png;*.jpg;*.jpeg;*.bmp;*.gif"), ("所有文件", "*.*")]
        )
        
        if file_path:
            try:
                img = Image.open(file_path)
                if img.mode != 'L':
                    img = img.convert('L')
                
                threshold = 200
                img = img.point(lambda x: 255 if x > threshold else 0)
                
                self.current_mask = np.array(img)
                self.current_mask_name = os.path.basename(file_path)
                self.custom_mask_label.config(text=self.current_mask_name)
                self.shape_var.set("自定义")
                self.status_var.set(f"已加载自定义形状: {self.current_mask_name}")
            except Exception as e:
                messagebox.showerror("错误", f"加载图片失败: {str(e)}")
                
    def import_text_file(self):
        file_path = filedialog.askopenfilename(
            title="选择文本文件",
            filetypes=[("文本文件", "*.txt;*.csv"), ("所有文件", "*.*")]
        )
        
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                self.text_input.delete('1.0', tk.END)
                self.text_input.insert('1.0', content)
                self.status_var.set(f"已导入文本文件: {os.path.basename(file_path)}")
                self.update_text_count()
            except Exception as e:
                messagebox.showerror("错误", f"读取文件失败: {str(e)}")
                
    def clear_text(self):
        self.text_input.delete('1.0', tk.END)
        self.status_var.set("已清空文本")
        self.update_text_count()
    
    def update_text_count(self, event=None):
        text = self.text_input.get('1.0', tk.END)
        char_count = len(text.replace('\n', '').replace(' ', ''))
        line_count = int(self.text_input.index('end-1c').split('.')[0])
        self.text_count_var.set(f"字符数: {char_count} | 行数: {line_count}")
        
    def analyze_text(self):
        text = self.text_input.get('1.0', tk.END).strip()
        
        if not text or text == "请在此输入文本内容，或从文件导入...":
            messagebox.showwarning("警告", "请先输入文本内容！")
            return
        
        self.status_var.set("正在分析文本...")
        self.root.update()
        
        stopwords_str = self.stopwords_var.get()
        custom_stopwords = set([w.strip() for w in stopwords_str.split(',') if w.strip()])
        
        words_with_pos = pseg.cut(text)
        
        pos_mapping = {
            'a': '形容词', 'ad': '副形词', 'an': '名形词', 'ag': '形容词语素',
            'b': '区别词', 'c': '连词', 'd': '副词', 'e': '叹词',
            'f': '方位词', 'g': '语素', 'h': '前接成分', 'i': '成语',
            'j': '简称略语', 'k': '后接成分', 'l': '习用语', 'm': '数词',
            'n': '名词', 'nr': '人名', 'ns': '地名', 'nt': '机构团体',
            'nz': '其他专名', 'ng': '名词语素', 'nl': '名词性惯用语',
            'o': '拟声词', 'p': '介词', 'q': '量词', 'r': '代词',
            's': '处所词', 't': '时间词', 'u': '助词', 'v': '动词',
            'vd': '副动词', 'vn': '名动词', 'vg': '动词语素', 'w': '标点符号',
            'x': '非语素字', 'y': '语气词', 'z': '状态词', 'un': '未知词'
        }
        
        word_pos_count = {}
        
        for word, pos in words_with_pos:
            if len(word) < 2 or word in custom_stopwords:
                continue
            
            pos_cn = pos_mapping.get(pos, pos)
            key = (word, pos_cn)
            
            if key in word_pos_count:
                word_pos_count[key] += 1
            else:
                word_pos_count[key] = 1
        
        if not word_pos_count:
            messagebox.showwarning("警告", "文本中没有有效的词语！")
            return
        
        self.word_analysis_data = word_pos_count
        
        self.show_word_selection_dialog(word_pos_count)
        
    def show_word_selection_dialog(self, word_pos_count):
        dialog = tk.Toplevel(self.root)
        dialog.title("词语选择 - 词性分类统计")
        dialog.geometry("900x700")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.configure(bg='#f5f7fa')
        
        main_frame = ttk.Frame(dialog, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        word_selection_state = {}
        for (word, pos), count in word_pos_count.items():
            word_selection_state[(word, pos)] = True
        
        toolbar = ttk.Frame(main_frame)
        toolbar.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Button(toolbar, text="全选", 
                  command=lambda: [self.select_all_words_with_state(tree, word_selection_state), update_selection_display()]).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="全不选", 
                  command=lambda: [self.deselect_all_words_with_state(tree, word_selection_state), update_selection_display()]).pack(side=tk.LEFT, padx=2)
        
        ttk.Separator(toolbar, orient='vertical').pack(side=tk.LEFT, padx=10, fill='y')
        
        ttk.Label(toolbar, text="词性筛选:").pack(side=tk.LEFT, padx=(5, 5))
        pos_filter = ttk.Combobox(toolbar, values=["全部"] + self.get_unique_pos(word_pos_count), width=12, state='readonly')
        pos_filter.set("全部")
        pos_filter.pack(side=tk.LEFT, padx=2)
        
        ttk.Button(toolbar, text="选中此词性", 
                  command=lambda: [self.select_current_pos(tree, word_selection_state), update_selection_display()]).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="取消此词性", 
                  command=lambda: [self.deselect_current_pos(tree, word_selection_state), update_selection_display()]).pack(side=tk.LEFT, padx=2)
        
        pos_filter.bind('<<ComboboxSelected>>', 
                       lambda e: self.filter_by_pos_with_state(tree, pos_filter.get(), word_pos_count, word_selection_state))
        
        columns = ('word', 'pos', 'count', 'select')
        tree_frame = ttk.Frame(main_frame)
        tree_frame.pack(fill=tk.BOTH, expand=True)
        
        tree_scroll_y = ttk.Scrollbar(tree_frame, orient="vertical")
        tree_scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        
        tree_scroll_x = ttk.Scrollbar(tree_frame, orient="horizontal")
        tree_scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        tree = ttk.Treeview(tree_frame, columns=columns, show='headings', 
                           yscrollcommand=tree_scroll_y.set, xscrollcommand=tree_scroll_x.set)
        tree.pack(fill=tk.BOTH, expand=True)
        
        tree_scroll_y.config(command=tree.yview)
        tree_scroll_x.config(command=tree.xview)
        
        tree.heading('word', text='词语')
        tree.heading('pos', text='词性')
        tree.heading('count', text='出现次数')
        tree.heading('select', text='选择')
        
        tree.column('word', width=150, minwidth=100)
        tree.column('pos', width=100, minwidth=80)
        tree.column('count', width=100, minwidth=60)
        tree.column('select', width=80, minwidth=60)
        
        sorted_words = sorted(word_pos_count.items(), key=lambda x: x[1], reverse=True)
        
        for (word, pos), count in sorted_words:
            select_mark = '✓' if word_selection_state[(word, pos)] else '✗'
            tag = 'selected' if word_selection_state[(word, pos)] else 'unselected'
            tree.insert('', tk.END, values=(word, pos, count, select_mark), tags=(tag,))
        
        tree.tag_configure('selected', background='#E8F5E9')
        tree.tag_configure('unselected', background='#FFFFFF')
        
        selection_info_frame = ttk.LabelFrame(main_frame, text="已选择词语", style='Section.TLabelframe', padding="10")
        selection_info_frame.pack(fill=tk.X, pady=10)
        
        selection_count_var = tk.StringVar()
        selection_count_label = ttk.Label(selection_info_frame, textvariable=selection_count_var, 
                                          font=('Microsoft YaHei UI', 10, 'bold'), foreground='#27ae60')
        selection_count_label.pack(anchor='w')
        
        selection_words_var = tk.StringVar()
        selection_words_label = ttk.Label(selection_info_frame, textvariable=selection_words_var, 
                                          font=('Microsoft YaHei UI', 9), foreground='#34495e', wraplength=850)
        selection_words_label.pack(anchor='w', pady=(5, 0))
        
        def update_selection_display():
            selected_items = [(word, pos) for (word, pos), selected in word_selection_state.items() if selected]
            selected_count = len(selected_items)
            total_count = len(word_selection_state)
            selection_count_var.set(f"已选择: {selected_count} / {total_count} 个词语")
            
            pos_words = {}
            for (word, pos), selected in word_selection_state.items():
                if selected:
                    if pos not in pos_words:
                        pos_words[pos] = []
                    pos_words[pos].append(word)
            
            pos_display = []
            for pos, words in sorted(pos_words.items()):
                pos_display.append(f"【{pos}】{', '.join(words[:10])}{'...' if len(words) > 10 else ''} ({len(words)}个)")
            selection_words_var.set("  |  ".join(pos_display) if pos_display else "无选择")
        
        def on_click(event):
            item = tree.identify_row(event.y)
            if item:
                values = tree.item(item, 'values')
                word, pos = values[0], values[1]
                current_state = word_selection_state[(word, pos)]
                word_selection_state[(word, pos)] = not current_state
                new_mark = '✓' if not current_state else '✗'
                new_tag = 'selected' if not current_state else 'unselected'
                tree.item(item, values=(values[0], values[1], values[2], new_mark), tags=(new_tag,))
                update_selection_display()
        
        tree.bind('<Button-1>', on_click)
        
        update_selection_display()
        
        info_frame = ttk.Frame(main_frame)
        info_frame.pack(fill=tk.X, pady=10)
        
        total_label = ttk.Label(info_frame, text=f"共 {len(word_pos_count)} 个词语")
        total_label.pack(side=tk.LEFT)
        
        pos_summary = self.get_pos_summary(word_pos_count)
        summary_label = ttk.Label(info_frame, text=f"  |  词性分布: {pos_summary}")
        summary_label.pack(side=tk.LEFT)
        
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=10)
        
        def confirm_selection():
            selected_words = {}
            for (word, pos), selected in word_selection_state.items():
                if selected:
                    selected_words[word] = word_pos_count[(word, pos)]
            
            if not selected_words:
                messagebox.showwarning("警告", "请至少选择一个词语！")
                return
            
            self.selected_words = selected_words
            self.status_var.set(f"已选择 {len(selected_words)} 个词语用于生成词云")
            dialog.destroy()
        
        ttk.Button(btn_frame, text="确认选择", command=confirm_selection).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="取消", command=dialog.destroy).pack(side=tk.RIGHT, padx=5)
        
        self.status_var.set(f"文本分析完成，共 {len(word_pos_count)} 个词语")
        
    def get_unique_pos(self, word_pos_count):
        pos_set = set()
        for (word, pos), count in word_pos_count.items():
            pos_set.add(pos)
        return sorted(list(pos_set))
    
    def get_pos_summary(self, word_pos_count):
        pos_count = {}
        for (word, pos), count in word_pos_count.items():
            if pos in pos_count:
                pos_count[pos] += count
            else:
                pos_count[pos] = count
        
        sorted_pos = sorted(pos_count.items(), key=lambda x: x[1], reverse=True)[:5]
        return ', '.join([f"{pos}({count})" for pos, count in sorted_pos])
    
    def select_all_words_with_state(self, tree, word_selection_state):
        for (word, pos), selected in word_selection_state.items():
            word_selection_state[(word, pos)] = True
        for item in tree.get_children():
            values = tree.item(item, 'values')
            tree.item(item, values=(values[0], values[1], values[2], '✓'), tags=('selected',))
    
    def deselect_all_words_with_state(self, tree, word_selection_state):
        for (word, pos), selected in word_selection_state.items():
            word_selection_state[(word, pos)] = False
        for item in tree.get_children():
            values = tree.item(item, 'values')
            tree.item(item, values=(values[0], values[1], values[2], '✗'), tags=('unselected',))
    
    def select_current_pos(self, tree, word_selection_state):
        for item in tree.get_children():
            values = tree.item(item, 'values')
            word, pos = values[0], values[1]
            word_selection_state[(word, pos)] = True
            tree.item(item, values=(values[0], values[1], values[2], '✓'), tags=('selected',))
    
    def deselect_current_pos(self, tree, word_selection_state):
        for item in tree.get_children():
            values = tree.item(item, 'values')
            word, pos = values[0], values[1]
            word_selection_state[(word, pos)] = False
            tree.item(item, values=(values[0], values[1], values[2], '✗'), tags=('unselected',))
    
    def filter_by_pos_with_state(self, tree, pos, word_pos_count, word_selection_state):
        for item in tree.get_children():
            tree.delete(item)
        
        sorted_words = sorted(word_pos_count.items(), key=lambda x: x[1], reverse=True)
        
        for (word, word_pos), count in sorted_words:
            if pos == "全部" or word_pos == pos:
                select_mark = '✓' if word_selection_state[(word, word_pos)] else '✗'
                tag = 'selected' if word_selection_state[(word, word_pos)] else 'unselected'
                tree.insert('', tk.END, values=(word, word_pos, count, select_mark), tags=(tag,))
        
    def import_stopwords_file(self):
        file_path = filedialog.askopenfilename(
            title="选择停用词文件",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")]
        )
        
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    stopwords = f.read().replace('\n', ',').replace(' ', ',')
                self.stopwords_var.set(stopwords)
                self.status_var.set("已导入停用词")
            except Exception as e:
                messagebox.showerror("错误", f"读取文件失败: {str(e)}")
                
    def choose_bg_color(self):
        color = colorchooser.askcolor(title="选择背景颜色", color=self.bg_color_var.get())
        if color[1]:
            self.bg_color_var.set(color[1])
            self.bg_color_btn.config(bg=color[1])
            
    def on_color_scheme_change(self):
        scheme = self.color_scheme_var.get()
        if scheme == "自定义配色":
            self.custom_color_frame.pack(fill=tk.X, pady=5)
        else:
            self.custom_color_frame.pack_forget()
            
    def get_color_func(self):
        scheme = self.color_scheme_var.get()
        
        color_palettes = {
            "随机配色": None,
            "暖色调": ["#FF6B6B", "#FF8E72", "#FFA07A", "#FFB347", "#FFCC33", "#FFD700"],
            "冷色调": ["#4ECDC4", "#45B7D1", "#5DADE2", "#3498DB", "#2980B9", "#1ABC9C"],
            "彩虹色": ["#FF6B6B", "#FFD93D", "#6BCB77", "#4D96FF", "#9B59B6", "#E74C3C"],
            "森林绿": ["#2ECC71", "#27AE60", "#1ABC9C", "#16A085", "#2ECC71", "#27AE60"],
            "海洋蓝": ["#3498DB", "#2980B9", "#1ABC9C", "#16A085", "#5DADE2", "#3498DB"],
            "日落橙": ["#E74C3C", "#E67E22", "#F39C12", "#D35400", "#C0392B", "#E74C3C"],
            "紫罗兰": ["#9B59B6", "#8E44AD", "#A569BD", "#7D3C98", "#5B2C6F", "#9B59B6"],
        }
        
        if scheme == "自定义配色":
            colors = self.custom_colors_var.get().split(',')
            return [c.strip() for c in colors if c.strip()]
        
        return color_palettes.get(scheme)
        
    def process_text(self, text):
        stopwords_str = self.stopwords_var.get()
        custom_stopwords = set([w.strip() for w in stopwords_str.split(',') if w.strip()])
        
        words = jieba.cut(text)
        
        filtered_words = [w for w in words if len(w) > 1 and w not in custom_stopwords]
        
        word_freq = Counter(filtered_words)
        
        return word_freq
        
    def generate_wordcloud(self):
        text = self.text_input.get('1.0', tk.END).strip()
        
        if not text or text == "请在此输入文本内容，或从文件导入...":
            messagebox.showwarning("警告", "请先输入文本内容！")
            return
        
        self.status_var.set("正在生成词云图...")
        self.root.update()
        
        try:
            if self.selected_words:
                word_freq = self.selected_words
            else:
                word_freq = self.process_text(text)
            
            if not word_freq:
                messagebox.showwarning("警告", "文本中没有有效的词语！")
                return
            
            width = self.width_var.get()
            height = self.height_var.get()
            
            mask = self.current_mask
            if mask is not None:
                mask = Image.fromarray(mask).resize((width, height), Image.Resampling.LANCZOS)
                mask = np.array(mask)
            
            bg_color = None if self.transparent_var.get() else self.bg_color_var.get()
            
            color_func = self.get_color_func()
            
            font_path = self.find_font_path()
            
            wc_params = {
                'width': width,
                'height': height,
                'max_words': self.max_words_var.get(),
                'min_font_size': self.min_font_var.get(),
                'max_font_size': self.max_font_var.get(),
                'margin': self.margin_var.get(),
                'prefer_horizontal': self.prefer_horizontal_var.get(),
                'background_color': bg_color,
                'mode': 'RGBA' if self.transparent_var.get() else 'RGB',
                'collocations': False,
                'relative_scaling': 0.5,
                'min_word_length': 1,
            }
            
            if font_path:
                wc_params['font_path'] = font_path
            
            if mask is not None:
                wc_params['mask'] = mask
            
            if color_func:
                wc_params['colormap'] = None
                from wordcloud import get_single_color_func
                wc_params['color_func'] = lambda *args, **kwargs: np.random.choice(color_func)
            else:
                wc_params['colormap'] = 'viridis'
            
            wc = WordCloud(**wc_params)
            wc.generate_from_frequencies(word_freq)
            
            self.generated_wordcloud = wc
            
            img_array = wc.to_array()
            self.preview_image = Image.fromarray(img_array)
            
            self.display_preview()
            
            self.status_var.set(f"词云图生成成功！共 {len(word_freq)} 个词语")
            
        except Exception as e:
            messagebox.showerror("错误", f"生成词云图失败: {str(e)}")
            self.status_var.set("生成失败")
            
    def find_font_path(self):
        font_name = self.font_var.get()
        
        font_paths = {
            "Microsoft YaHei": "C:/Windows/Fonts/msyh.ttc",
            "SimHei": "C:/Windows/Fonts/simhei.ttf",
            "SimSun": "C:/Windows/Fonts/simsun.ttc",
            "KaiTi": "C:/Windows/Fonts/simkai.ttf",
            "FangSong": "C:/Windows/Fonts/simfang.ttf",
        }
        
        if font_name in font_paths:
            path = font_paths[font_name]
            if os.path.exists(path):
                return path
        
        return None
        
    def display_preview(self):
        if self.preview_image is None:
            return
            
        canvas_width = self.preview_canvas.winfo_width()
        canvas_height = self.preview_canvas.winfo_height()
        
        if canvas_width < 10 or canvas_height < 10:
            self.root.after(100, self.display_preview)
            return
        
        zoom = self.zoom_var.get()
        
        img_width, img_height = self.preview_image.size
        scale = min((canvas_width - 20) / img_width, (canvas_height - 20) / img_height) * zoom
        
        new_width = int(img_width * scale)
        new_height = int(img_height * scale)
        
        if new_width > 0 and new_height > 0:
            resized_img = self.preview_image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            self.tk_image = ImageTk.PhotoImage(resized_img)
            
            self.preview_canvas.delete("all")
            
            x = canvas_width // 2
            y = canvas_height // 2
            self.preview_canvas.create_image(x, y, image=self.tk_image, anchor='center')
            
    def on_canvas_resize(self, event):
        if self.preview_image is not None:
            self.display_preview()
            
    def zoom_preview(self, factor):
        current = self.zoom_var.get()
        new_zoom = max(0.1, min(3.0, current * factor))
        self.zoom_var.set(new_zoom)
        self.display_preview()
        
    def reset_zoom(self):
        self.zoom_var.set(1.0)
        self.display_preview()
        
    def save_wordcloud(self):
        if self.generated_wordcloud is None:
            messagebox.showwarning("警告", "请先生成词云图！")
            return
        
        file_path = filedialog.asksaveasfilename(
            title="保存词云图",
            defaultextension=".png",
            filetypes=[("PNG图片", "*.png"), ("JPEG图片", "*.jpg"), ("所有文件", "*.*")]
        )
        
        if file_path:
            try:
                scale = int(self.export_scale_var.get().replace('x', ''))
                
                if scale > 1:
                    width = self.width_var.get() * scale
                    height = self.height_var.get() * scale
                    
                    self.status_var.set("正在生成高清图片...")
                    self.root.update()
                    
                    mask = self.current_mask
                    if mask is not None:
                        mask = Image.fromarray(mask).resize((width, height), Image.Resampling.LANCZOS)
                        mask = np.array(mask)
                    
                    if self.selected_words:
                        word_freq = self.selected_words
                    else:
                        word_freq = self.process_text(self.text_input.get('1.0', tk.END).strip())
                    
                    wc_params = {
                        'width': width,
                        'height': height,
                        'max_words': self.max_words_var.get(),
                        'min_font_size': self.min_font_var.get() * scale,
                        'max_font_size': self.max_font_var.get() * scale,
                        'margin': self.margin_var.get() * scale,
                        'prefer_horizontal': self.prefer_horizontal_var.get(),
                        'background_color': None if self.transparent_var.get() else self.bg_color_var.get(),
                        'mode': 'RGBA' if self.transparent_var.get() else 'RGB',
                    }
                    
                    font_path = self.find_font_path()
                    if font_path:
                        wc_params['font_path'] = font_path
                    
                    if mask is not None:
                        wc_params['mask'] = mask
                    
                    color_func = self.get_color_func()
                    if color_func:
                        wc_params['color_func'] = lambda *args, **kwargs: np.random.choice(color_func)
                    
                    wc = WordCloud(**wc_params)
                    wc.generate_from_frequencies(word_freq)
                    
                    img = wc.to_image()
                else:
                    img = self.preview_image
                
                img.save(file_path, quality=95)
                self.status_var.set(f"图片已保存: {os.path.basename(file_path)}")
                messagebox.showinfo("成功", f"词云图已保存到:\n{file_path}")
                
            except Exception as e:
                messagebox.showerror("错误", f"保存失败: {str(e)}")

    def show_crawler_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("网页爬虫 - 文本抓取")
        dialog.geometry("700x600")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.configure(bg='#f5f7fa')
        
        self.crawler_dialog = dialog
        
        main_frame = ttk.Frame(dialog, padding="15")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        url_frame = ttk.LabelFrame(main_frame, text="网页地址", style='Section.TLabelframe', padding="10")
        url_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(url_frame, text="URL:").pack(side=tk.LEFT)
        self.crawler_url_var = tk.StringVar()
        url_entry = ttk.Entry(url_frame, textvariable=self.crawler_url_var, width=70)
        url_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        login_frame = ttk.LabelFrame(main_frame, text="登录设置", style='Section.TLabelframe', padding="10")
        login_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.need_login_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(login_frame, text="需要登录", variable=self.need_login_var,
                       command=self.toggle_login_options).pack(anchor='w')
        
        self.login_options_frame = ttk.Frame(login_frame)
        self.login_options_frame.pack(fill=tk.X, pady=5)
        
        login_method_frame = ttk.Frame(self.login_options_frame)
        login_method_frame.pack(fill=tk.X, pady=2)
        
        ttk.Label(login_method_frame, text="登录方式:").pack(side=tk.LEFT)
        self.login_method_var = tk.StringVar(value="manual")
        ttk.Radiobutton(login_method_frame, text="手动登录", value="manual",
                       variable=self.login_method_var, command=self.toggle_login_method).pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(login_method_frame, text="Cookie登录", value="cookie",
                       variable=self.login_method_var, command=self.toggle_login_method).pack(side=tk.LEFT)
        
        self.manual_login_frame = ttk.Frame(self.login_options_frame)
        self.manual_login_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(self.manual_login_frame, text="等待时间(秒):").pack(side=tk.LEFT)
        self.wait_time_var = tk.IntVar(value=60)
        ttk.Spinbox(self.manual_login_frame, from_=10, to=300, 
                   textvariable=self.wait_time_var, width=8).pack(side=tk.LEFT, padx=5)
        ttk.Label(self.manual_login_frame, text="(登录后自动继续)", 
                 foreground="#7f8c8d").pack(side=tk.LEFT, padx=5)
        
        self.cookie_login_frame = ttk.Frame(self.login_options_frame)
        
        cookie_text_frame = ttk.Frame(self.cookie_login_frame)
        cookie_text_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(cookie_text_frame, text="Cookie (JSON格式):").pack(anchor='w')
        self.cookie_text = tk.Text(cookie_text_frame, height=4, wrap=tk.WORD, font=('Consolas', 9),
                                    bg='white', fg='#2c3e50', insertbackground='#3498db',
                                    relief='solid', bd=1, padx=5, pady=5)
        self.cookie_text.pack(fill=tk.X, pady=2)
        self.cookie_text.insert('1.0', '{"name": "value", "session_id": "xxx"}')
        
        ttk.Label(cookie_text_frame, text="示例: {'key1': 'value1', 'key2': 'value2'}", 
                 foreground="#7f8c8d", font=('Microsoft YaHei UI', 8)).pack(anchor='w')
        
        self.login_options_frame.pack_forget()
        
        extract_frame = ttk.LabelFrame(main_frame, text="文本提取设置", style='Section.TLabelframe', padding="10")
        extract_frame.pack(fill=tk.X, pady=(0, 10))
        
        extract_method_frame = ttk.Frame(extract_frame)
        extract_method_frame.pack(fill=tk.X, pady=2)
        
        ttk.Label(extract_method_frame, text="提取方式:").pack(side=tk.LEFT)
        self.extract_method_var = tk.StringVar(value="full")
        ttk.Radiobutton(extract_method_frame, text="整个页面", value="full",
                       variable=self.extract_method_var, command=self.toggle_extract_method).pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(extract_method_frame, text="CSS选择器", value="css",
                       variable=self.extract_method_var, command=self.toggle_extract_method).pack(side=tk.LEFT)
        
        self.css_selector_frame = ttk.Frame(extract_frame)
        
        css_input_frame = ttk.Frame(self.css_selector_frame)
        css_input_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(css_input_frame, text="CSS选择器:").pack(side=tk.LEFT)
        self.css_selector_var = tk.StringVar(value="p, h1, h2, h3, article, .content")
        ttk.Entry(css_input_frame, textvariable=self.css_selector_var, width=50).pack(side=tk.LEFT, padx=5)
        
        ttk.Label(self.css_selector_frame, text="常用选择器: p(段落), h1-h6(标题), article(文章), .content(内容类)", 
                 foreground="#7f8c8d", font=('Microsoft YaHei UI', 8)).pack(anchor='w')
        
        status_frame = ttk.LabelFrame(main_frame, text="爬取状态", style='Section.TLabelframe', padding="10")
        status_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        self.crawler_status_var = tk.StringVar(value="就绪 - 请输入网页地址并点击开始爬取")
        ttk.Label(status_frame, textvariable=self.crawler_status_var, 
                 wraplength=600, foreground='#2980b9').pack(anchor='w')
        
        self.crawler_log = tk.Text(status_frame, height=6, wrap=tk.WORD, font=('Consolas', 9),
                                    bg='#2c3e50', fg='#ecf0f1', insertbackground='#ecf0f1',
                                    relief='solid', bd=1, padx=5, pady=5)
        self.crawler_log.pack(fill=tk.BOTH, expand=True, pady=5)
        
        log_scrollbar = ttk.Scrollbar(status_frame, orient="vertical", command=self.crawler_log.yview)
        self.crawler_log.configure(yscrollcommand=log_scrollbar.set)
        
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X)
        
        self.crawler_paused = False
        self.pause_btn = ttk.Button(btn_frame, text="暂停", command=self.toggle_pause_crawl)
        self.pause_btn.pack(side=tk.RIGHT, padx=5)
        self.pause_btn.config(state='disabled')
        
        self.crawl_btn = ttk.Button(btn_frame, text="开始爬取", command=self.start_crawl)
        self.crawl_btn.pack(side=tk.RIGHT, padx=5)
        
        ttk.Button(btn_frame, text="取消", command=dialog.destroy).pack(side=tk.RIGHT, padx=5)
        
    def toggle_login_options(self):
        if self.need_login_var.get():
            self.login_options_frame.pack(fill=tk.X, pady=5)
            self.toggle_login_method()
        else:
            self.login_options_frame.pack_forget()
            
    def toggle_login_method(self):
        if self.login_method_var.get() == "manual":
            self.manual_login_frame.pack(fill=tk.X, pady=5)
            self.cookie_login_frame.pack_forget()
        else:
            self.manual_login_frame.pack_forget()
            self.cookie_login_frame.pack(fill=tk.X, pady=5)
            
    def toggle_extract_method(self):
        if self.extract_method_var.get() == "css":
            self.css_selector_frame.pack(fill=tk.X, pady=5)
        else:
            self.css_selector_frame.pack_forget()
            
    def log_crawler(self, message):
        self.crawler_log.insert(tk.END, f"[{time.strftime('%H:%M:%S')}] {message}\n")
        self.crawler_log.see(tk.END)
        
    def toggle_pause_crawl(self):
        if self.crawler_paused:
            self.crawler_paused = False
            self.pause_btn.config(text="暂停")
            self.crawler_status_var.set("正在爬取...")
            self.log_crawler("爬取已继续")
        else:
            self.crawler_paused = True
            self.pause_btn.config(text="继续")
            self.crawler_status_var.set("已暂停 - 点击继续恢复")
            self.log_crawler("爬取已暂停")
    
    def check_paused(self):
        while self.crawler_paused:
            time.sleep(0.1)
        
    def start_crawl(self):
        url = self.crawler_url_var.get().strip()
        
        if not url:
            messagebox.showwarning("警告", "请输入网页地址！")
            return
            
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
            self.crawler_url_var.set(url)
        
        self.crawler_log.delete('1.0', tk.END)
        self.log_crawler(f"开始爬取: {url}")
        
        self.crawler_paused = False
        self.pause_btn.config(state='normal', text="暂停")
        self.crawl_btn.config(state='disabled')
        self.crawler_status_var.set("正在爬取...")
        
        thread = threading.Thread(target=self.crawl_webpage, args=(url,), daemon=True)
        thread.start()
        
    def analyze_page_structure(self, page):
        self.check_paused()
        self.log_crawler("正在分析网页结构...")
        self.root.after(0, lambda: self.crawler_status_var.set("正在分析网页结构..."))
        
        content_areas = []
        
        useless_selectors = [
            'nav', 'header', 'footer', 'aside', '.nav', '.header', '.footer',
            '.sidebar', '.advertisement', '.ad-', '.ads', '#ad', '.menu',
            '.navigation', '.social-share', '.comment-form', '.related-posts',
            'script', 'style', 'noscript', 'iframe', '.popup', '.modal'
        ]
        
        content_selectors = [
            ('article', '文章内容'),
            ('.article', '文章区域'),
            ('.content', '内容区域'),
            ('.post-content', '文章内容'),
            ('.entry-content', '文章内容'),
            ('.main-content', '主要内容'),
            ('main', '主要内容'),
            ('#content', '内容区域'),
            ('#main', '主要内容'),
            ('.text-content', '文本内容'),
            ('.post', '文章'),
            ('.detail', '详情内容'),
            ('.news-content', '新闻内容'),
            ('.List-item', '知乎列表项'),
            ('[data-zop-feedlist]', '知乎内容区'),
            ('.ContentItem', '知乎内容项'),
        ]
        
        for selector, area_name in content_selectors:
            try:
                elements = page.eles(f'css:{selector}')
                for idx, ele in enumerate(elements):
                    self.check_paused()
                    try:
                        text = ele.text
                        if text and len(text.strip()) > 50:
                            is_useless = False
                            for useless in useless_selectors:
                                parent = ele.parent()
                                depth = 0
                                while parent and depth < 5:
                                    try:
                                        if parent.attr('class') and useless.replace('.', '') in parent.attr('class'):
                                            is_useless = True
                                            break
                                        if parent.tag and parent.tag.lower() == useless.replace('.', '').replace('#', ''):
                                            is_useless = True
                                            break
                                    except:
                                        pass
                                    try:
                                        parent = parent.parent()
                                    except:
                                        break
                                    depth += 1
                                if is_useless:
                                    break
                            
                            if not is_useless:
                                preview = text[:100].replace('\n', ' ') + '...' if len(text) > 100 else text.replace('\n', ' ')
                                content_areas.append({
                                    'element': ele,
                                    'name': f"{area_name} #{idx + 1}",
                                    'text': text,
                                    'length': len(text),
                                    'preview': preview,
                                    'selector': selector
                                })
                    except Exception as e:
                        continue
            except:
                continue
        
        if not content_areas:
            self.log_crawler("未找到明确内容区域，尝试提取页面主要文本...")
            try:
                body = page.ele('css:body')
                if body:
                    all_text = body.text
                    if all_text and len(all_text.strip()) > 50:
                        preview = all_text[:100].replace('\n', ' ') + '...'
                        content_areas.append({
                            'element': body,
                            'name': '页面全部文本',
                            'text': all_text,
                            'length': len(all_text),
                            'preview': preview,
                            'selector': 'body'
                        })
            except:
                pass
        
        content_areas.sort(key=lambda x: x['length'], reverse=True)
        
        self.log_crawler(f"分析完成，发现 {len(content_areas)} 个内容区域")
        return content_areas

    def smart_expand_content(self, page):
        self.check_paused()
        self.log_crawler("正在检测可展开内容...")
        self.root.after(0, lambda: self.crawler_status_var.set("正在检测可展开内容..."))
        
        expand_keywords = [
            '展开', '全文', '更多', '查看', '阅读', '显示', '加载',
            'expand', 'more', 'show', 'read', 'load', 'view all',
            '查看更多', '展开全文', '阅读全文', '加载更多', '显示更多',
            '展开详情', '查看详情', '显示全部'
        ]
        
        skip_keywords = [
            '详情页', '进入', '跳转', '访问', '前往', '链接',
            'go to', 'visit', 'link', 'jump', 'redirect'
        ]
        
        expand_selectors = [
            'button', 'span', 'div.clickable', '.expand', '.more',
            '[class*="expand"]', '[class*="more"]', '[class*="show"]',
            '[onclick*="expand"]', '[onclick*="show"]', '[onclick*="more"]'
        ]
        
        expanded_count = 0
        current_url = page.url
        
        for selector in expand_selectors:
            try:
                elements = page.eles(f'css:{selector}')
                for ele in elements:
                    self.check_paused()
                    try:
                        ele_text = ele.text.lower() if ele.text else ''
                        ele_class = ele.attr('class') or ''
                        ele_onclick = ele.attr('onclick') or ''
                        
                        should_skip = False
                        for skip_kw in skip_keywords:
                            if skip_kw in ele_text or skip_kw in ele_class.lower():
                                should_skip = True
                                break
                        
                        if should_skip:
                            continue
                        
                        should_click = False
                        for keyword in expand_keywords:
                            if keyword.lower() in ele_text or keyword.lower() in ele_class.lower() or keyword.lower() in ele_onclick.lower():
                                should_click = True
                                break
                        
                        if should_click:
                            try:
                                self.log_crawler(f"尝试展开: {ele_text[:30] if ele_text else '(按钮)'}")
                                ele.click()
                                time.sleep(0.5)
                                
                                new_url = page.url
                                if new_url != current_url:
                                    self.log_crawler("检测到页面跳转，正在返回...")
                                    page.back()
                                    time.sleep(0.5)
                                    continue
                                
                                expanded_count += 1
                            except:
                                continue
                    except:
                        continue
            except:
                continue
        
        try:
            link_elements = page.eles('css:a')
            for ele in link_elements:
                self.check_paused()
                try:
                    ele_text = ele.text.lower() if ele.text else ''
                    ele_class = ele.attr('class') or ''
                    ele_onclick = ele.attr('onclick') or ''
                    ele_href = ele.attr('href') or ''
                    
                    should_skip = False
                    for skip_kw in skip_keywords:
                        if skip_kw in ele_text or skip_kw in ele_class.lower():
                            should_skip = True
                            break
                    
                    if should_skip:
                        continue
                    
                    if ele_href and not ele_href.startswith(('javascript:', '#', 'void(0)')):
                        if ele_href.startswith('http') or ele_href.startswith('/') or ele_href.startswith('.'):
                            continue
                    
                    should_click = False
                    for keyword in expand_keywords:
                        if keyword.lower() in ele_text or keyword.lower() in ele_class.lower() or keyword.lower() in ele_onclick.lower():
                            should_click = True
                            break
                    
                    if should_click:
                        try:
                            self.log_crawler(f"尝试展开链接: {ele_text[:30] if ele_text else '(链接)'}")
                            ele.click()
                            time.sleep(0.5)
                            
                            new_url = page.url
                            if new_url != current_url:
                                self.log_crawler("检测到页面跳转，正在返回...")
                                page.back()
                                time.sleep(0.5)
                                continue
                            
                            expanded_count += 1
                        except:
                            continue
                except:
                    continue
        except:
            pass
        
        if expanded_count > 0:
            self.log_crawler(f"成功展开 {expanded_count} 个折叠区域")
            time.sleep(1)
        else:
            self.log_crawler("未发现需要展开的内容")
        
        return expanded_count

    def show_content_selection_dialog(self, content_areas, page, url):
        dialog = tk.Toplevel(self.root)
        dialog.title("内容选择 - 智能分析结果")
        dialog.geometry("800x600")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.configure(bg='#f5f7fa')
        
        main_frame = ttk.Frame(dialog, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        info_frame = ttk.Frame(main_frame)
        info_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(info_frame, text=f"网页: {url[:50]}{'...' if len(url) > 50 else ''}", 
                 font=('Microsoft YaHei UI', 9)).pack(anchor='w')
        ttk.Label(info_frame, text=f"共发现 {len(content_areas)} 个内容区域，请选择要提取的内容", 
                 font=('Microsoft YaHei UI', 9), foreground='#2980b9').pack(anchor='w')
        
        toolbar = ttk.Frame(main_frame)
        toolbar.pack(fill=tk.X, pady=5)
        
        def select_all():
            for item in tree.get_children():
                values = tree.item(item, 'values')
                tree.item(item, values=(values[0], values[1], values[2], '✓'), tags=('selected',))
        
        def deselect_all():
            for item in tree.get_children():
                values = tree.item(item, 'values')
                tree.item(item, values=(values[0], values[1], values[2], '✗'), tags=('unselected',))
        
        ttk.Button(toolbar, text="全选", command=select_all).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="全不选", command=deselect_all).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="重新展开内容", command=lambda: self.re_expand_and_analyze(dialog, page, url)).pack(side=tk.LEFT, padx=10)
        
        tree_frame = ttk.Frame(main_frame)
        tree_frame.pack(fill=tk.BOTH, expand=True)
        
        tree_scroll_y = ttk.Scrollbar(tree_frame, orient="vertical")
        tree_scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        
        columns = ('select', 'name', 'length', 'preview')
        tree = ttk.Treeview(tree_frame, columns=columns, show='headings', 
                           yscrollcommand=tree_scroll_y.set)
        tree.pack(fill=tk.BOTH, expand=True)
        tree_scroll_y.config(command=tree.yview)
        
        tree.heading('select', text='选择')
        tree.heading('name', text='区域名称')
        tree.heading('length', text='字符数')
        tree.heading('preview', text='内容预览')
        
        tree.column('select', width=50, minwidth=50)
        tree.column('name', width=150, minwidth=100)
        tree.column('length', width=80, minwidth=60)
        tree.column('preview', width=400, minwidth=200)
        
        for area in content_areas:
            tree.insert('', tk.END, values=('✓', area['name'], area['length'], area['preview']), 
                       tags=('selected',))
        
        tree.tag_configure('selected', background='#E8F5E9')
        tree.tag_configure('unselected', background='#FFFFFF')
        
        def on_click(event):
            item = tree.identify_row(event.y)
            if item:
                values = tree.item(item, 'values')
                if values[0] == '✓':
                    tree.item(item, values=('✗', values[1], values[2], values[3]), tags=('unselected',))
                else:
                    tree.item(item, values=('✓', values[1], values[2], values[3]), tags=('selected',))
        
        tree.bind('<Button-1>', on_click)
        
        preview_frame = ttk.LabelFrame(main_frame, text="选中内容预览", padding="5")
        preview_frame.pack(fill=tk.X, pady=5)
        
        preview_text = tk.Text(preview_frame, height=6, wrap=tk.WORD, font=('Microsoft YaHei UI', 9))
        preview_text.pack(fill=tk.X)
        
        def on_select(event):
            item = tree.identify_row(event.y)
            if item:
                idx = tree.index(item)
                if idx < len(content_areas):
                    preview_text.delete('1.0', tk.END)
                    preview_text.insert('1.0', content_areas[idx]['text'][:500] + '...')
        
        tree.bind('<ButtonRelease-1>', on_select)
        
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=10)
        
        def confirm_selection():
            selected_texts = []
            for item in tree.get_children():
                values = tree.item(item, 'values')
                if values[0] == '✓':
                    idx = tree.index(item)
                    if idx < len(content_areas):
                        selected_texts.append(content_areas[idx]['text'])
            
            if not selected_texts:
                messagebox.showwarning("警告", "请至少选择一个内容区域！")
                return
            
            combined_text = '\n\n'.join(selected_texts)
            self.root.after(0, lambda: self.import_crawled_text(combined_text))
            dialog.destroy()
        
        ttk.Button(btn_frame, text="确认提取", command=confirm_selection).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="取消", command=dialog.destroy).pack(side=tk.RIGHT, padx=5)
        
        self.log_crawler("请选择要提取的内容区域")

    def re_expand_and_analyze(self, dialog, page, url):
        dialog.destroy()
        self.smart_expand_content(page)
        content_areas = self.analyze_page_structure(page)
        if content_areas:
            self.show_content_selection_dialog(content_areas, page, url)
        else:
            messagebox.showwarning("警告", "未找到有效内容区域")

    def crawl_webpage(self, url):
        try:
            from DrissionPage import ChromiumPage, ChromiumOptions
            
            self.log_crawler("正在启动浏览器...")
            self.root.after(0, lambda: self.crawler_status_var.set("正在启动浏览器..."))
            
            co = ChromiumOptions()
            co.headless(False)
            co.set_argument('--disable-gpu')
            co.set_argument('--no-sandbox')
            
            page = ChromiumPage(addr_or_opts=co)
            self.crawler_page = page
            
            self.log_crawler("浏览器启动成功")
            self.check_paused()
            
            if self.need_login_var.get():
                if self.login_method_var.get() == "cookie":
                    cookie_str = self.cookie_text.get('1.0', tk.END).strip()
                    if cookie_str and cookie_str != '{"name": "value", "session_id": "xxx"}':
                        try:
                            cookies = json.loads(cookie_str)
                            self.log_crawler("正在注入Cookie...")
                            for name, value in cookies.items():
                                page.set.cookies(name, value)
                            self.log_crawler("Cookie注入成功")
                        except json.JSONDecodeError as e:
                            self.log_crawler(f"Cookie格式错误: {str(e)}")
                            self.root.after(0, lambda: messagebox.showerror("错误", f"Cookie格式错误: {str(e)}"))
                            self.root.after(0, lambda: self.crawl_btn.config(state='normal'))
                            return
                else:
                    self.log_crawler("请在浏览器中手动完成登录...")
                    self.root.after(0, lambda: self.crawler_status_var.set("请在浏览器中手动完成登录..."))
                    
                    wait_time = self.wait_time_var.get()
                    for i in range(wait_time, 0, -1):
                        self.root.after(0, lambda t=i: self.crawler_status_var.set(f"等待登录... {t}秒后继续"))
                        time.sleep(1)
                    
                    self.log_crawler("等待结束，继续爬取...")
            
            self.log_crawler(f"正在访问: {url}")
            self.check_paused()
            self.root.after(0, lambda: self.crawler_status_var.set("正在加载页面..."))
            
            page.get(url)
            
            time.sleep(2)
            
            self.smart_expand_content(page)
            
            content_areas = self.analyze_page_structure(page)
            
            if not content_areas:
                self.log_crawler("未找到有效内容，尝试提取整个页面...")
                text_content = page.html
                self.root.after(0, lambda: self.import_crawled_text(text_content))
                self.log_crawler("爬取完成！")
                self.root.after(0, lambda: self.crawler_status_var.set("爬取完成！文本已导入"))
            else:
                self.root.after(0, lambda: self.show_content_selection_dialog(content_areas, page, url))
            
            self.root.after(0, lambda: self.crawl_btn.config(state='normal'))
            self.root.after(0, lambda: self.pause_btn.config(state='disabled'))
            
        except ImportError:
            error_msg = "未安装DrissionPage库，请运行: pip install DrissionPage"
            self.log_crawler(error_msg)
            self.root.after(0, lambda: messagebox.showerror("错误", error_msg))
            self.root.after(0, lambda: self.crawl_btn.config(state='normal'))
            self.root.after(0, lambda: self.pause_btn.config(state='disabled'))
        except Exception as e:
            error_msg = f"爬取失败: {str(e)}"
            self.log_crawler(error_msg)
            self.root.after(0, lambda: messagebox.showerror("错误", error_msg))
            self.root.after(0, lambda: self.crawler_status_var.set(f"爬取失败: {str(e)}"))
            self.root.after(0, lambda: self.crawl_btn.config(state='normal'))
            self.root.after(0, lambda: self.pause_btn.config(state='disabled'))
            
    def import_crawled_text(self, text):
        self.text_input.delete('1.0', tk.END)
        self.text_input.insert('1.0', text)
        self.status_var.set(f"已从网页导入文本，共 {len(text)} 个字符")
        self.update_text_count()
        
        if self.crawler_dialog:
            self.crawler_dialog.lift()


def main():
    root = tk.Tk()
    
    try:
        root.iconbitmap(default='')
    except:
        pass
    
    app = WordCloudGenerator(root)
    root.mainloop()


if __name__ == "__main__":
    main()
