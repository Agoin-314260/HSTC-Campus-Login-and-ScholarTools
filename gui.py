# -*- coding: utf-8 -*-
"""
界面模块（CustomTkinter 图形界面，Apple / iOS 风格，自适应浅色 / 深色）

结构：
  顶部标题（软件图标 + 名称 + 右上角外观切换：跟随系统 / 浅色 / 深色）
  卡片一：校园网登录（账号共用 + 校园网密码 + 保存凭证 / 立即登录）
  卡片二：VPN 认证（Panabit 上网验证，独立的 VPN 认证密码 + 登录 VPN 认证）
  卡片三：自启动（可选：两者都启动 / 仅校园网登录 / 仅 VPN 登录 / 手动）
  底部：赞赏码 + 反馈 / 开源 / 手机版 / 免责声明 链接
首次打开时若检测到旧版凭证文件，自动迁移为 DPAPI 存储。
"""
import os
import sys
import webbrowser
import threading
from tkinter import messagebox

import customtkinter as ctk
from PIL import Image

import credential_storage as 凭证存储
import login_core as 登录核心
import panabit_core as VPN认证核心
import autostart_manager as 自启动管理

# 凭证已保存时密码输入框显示的占位内容（账号直接显示真实账号）
_密码占位 = "********"
_VPN密码占位 = "********"

# ===== 颜色（Apple iOS 风格，元组为 (浅色, 深色)，跟随外观模式自动切换） =====
_背景色 = ("#F2F2F7", "#000000")
_卡片色 = ("#FFFFFF", "#1C1C1E")
_主文字色 = ("#1C1C1E", "#FFFFFF")
_次文字色 = ("#8E8E93", "#98989F")
_占位色 = ("#AEAEB2", "#6C6C70")
_主蓝 = ("#007AFF", "#0A84FF")
_主蓝深 = ("#0062CC", "#409CFF")
_成功色 = ("#34C759", "#30D158")
_失败色 = ("#FF3B30", "#FF453A")
_提示色 = ("#007AFF", "#0A84FF")
_输入底色 = ("#F2F2F7", "#2C2C2E")
_输入边框 = ("#E5E5EA", "#3A3A3C")
_次要按钮底色 = ("#E9E9EE", "#2C2C2E")
_次要按钮深 = ("#DCDCE2", "#3A3A3C")
_分隔色 = ("#E5E5EA", "#3A3A3C")
_白 = ("#FFFFFF", "#FFFFFF")

# 开源仓库与问题反馈地址
_开源地址 = "https://github.com/Agoin-314260/HSTC-Campus-Login-and-ScholarTools"
_反馈地址 = _开源地址 + "/issues"
# 手机版（Android）仓库地址
_手机版地址 = "https://github.com/Agoin-314260/HSTC-Android-Login-and-ScholarTools"

# 外观模式 → CustomTkinter 取值 / 按钮显示名
_外观映射 = {"system": "System", "light": "Light", "dark": "Dark"}
_外观名称 = {"system": "自动", "light": "浅色", "dark": "深色"}

# 自启动方式可选值（顺序即界面按钮顺序）
_自启模式列表 = [
    ("both", "两者都启动"),
    ("campus", "仅校园网登录"),
    ("vpn", "仅 VPN 登录"),
    ("manual", "手动（不自动）"),
]

# 免责声明文本（与 README「免责声明」章节保持一致）
_免责声明文本 = """1. 仅限学习与个人正常使用：本项目为个人学习网络编程与协议自动化而编写，仅供在遵守法律法规和学校校园网管理规定的前提下用于个人正常上网，不得用于任何商业用途、非法用途或干扰校园网正常秩序的行为。

2. 非学校官方项目：本项目与韩山师范学院、校园网运营商及 Scholar 服务方均无任何关联，不代表任何官方立场；涉及的接口、域名、证书等均来自公开登录页面与官方客户端，若相关方要求可随时停止使用并删除。

3. 账号与密码安全：电脑版账号密码仅经 Windows DPAPI 加密（绑定本机当前 Windows 用户）保存于本机注册表，手机版仅使用 Android Keystore AES-256-GCM 加密保存在本机；两端均不收集、不上传任何数据。请自行妥善保管账号密码，遵守学校关于校园网账号使用的规定，因账号外借、泄露、封禁等造成的后果由使用者自行承担。

4. 根证书提示（手机版）：为访问中转节点需手动信任内置的 Scholar Root CA v1/v2，安装后访问相关中转站点时流量会经过中转节点，证书持有者具备解密相应流量的条件；请自行确认是否接受这一风险，重要站点只用 HTTPS 访问，不使用时建议在系统设置中移除该证书。

5. 服务可用性：登录与分流依赖校园网认证网关（hscas CAS / 门户 rz.hstc.edu.cn）、VPN 认证网关（Panabit / rz1.hstc.edu.cn）、第三方 DoH 接口（doh.scholar.work）及中转节点，本项目不对其可用性、稳定性、准确性做任何承诺，认证协议、接口或校园网策略变更后可能随时失效。

6. 责任限制：本软件按“现状”提供，不附带任何明示或暗示的担保；因使用或无法使用本软件造成的任何直接或间接损失（包括但不限于网络中断、账号异常、数据丢失、设备问题等），作者不承担任何责任。

7. 版权与致谢：部分流程与思路参考了 HexBlank/HSTC-campus-login-android、原桌面端 Scholar Tools（scholartools.exe）及 ScholarTool 官方使用说明，相关权利归各原作者所有；如涉及侵权，请联系删除。

使用本项目即表示您已阅读并同意以上声明；否则请勿下载、安装或使用。"""


def _资源路径(文件名):
    """获取随程序打包的数据文件路径（PyInstaller onefile 运行时解压到临时目录）"""
    if getattr(sys, "frozen", False):
        return os.path.join(sys._MEIPASS, 文件名)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), 文件名)


def 应用外观(模式):
    """设置全局外观模式：system=跟随系统 / light=浅色 / dark=深色"""
    ctk.set_appearance_mode(_外观映射.get(模式, "System"))


def _冻结窗口重绘(窗口):
    """暂停窗口绘制（WM_SETREDRAW），避免切换外观时逐控件重绘闪黑块；返回是否已冻结"""
    if os.name != "nt":
        return False
    try:
        import ctypes
        窗口.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(窗口.winfo_id()) or 窗口.winfo_id()
        ctypes.windll.user32.SendMessageW(hwnd, 0x000B, 0, 0)  # WM_SETREDRAW = FALSE
        return True
    except Exception:
        return False


def _恢复窗口重绘(窗口, 已冻结):
    """恢复绘制并立即整体重绘（RDW_INVALIDATE|RDW_ERASE|RDW_ALLCHILDREN|RDW_UPDATENOW）"""
    if not 已冻结:
        窗口.update_idletasks()
        return
    try:
        import ctypes
        hwnd = ctypes.windll.user32.GetParent(窗口.winfo_id()) or 窗口.winfo_id()
        ctypes.windll.user32.SendMessageW(hwnd, 0x000B, 1, 0)  # WM_SETREDRAW = TRUE
        ctypes.windll.user32.RedrawWindow(hwnd, None, None, 0x0185)
    except Exception:
        pass
    窗口.update_idletasks()


class 登录界面:
    def __init__(self, 根窗口):
        self.根窗口 = 根窗口
        try:
            self._外观 = 凭证存储.读取外观模式()
        except Exception:
            self._外观 = "system"
        try:
            self._自启模式 = 凭证存储.读取自启动模式()
        except Exception:
            self._自启模式 = "both"
        if self._自启模式 not in [键 for 键, _ in _自启模式列表]:
            self._自启模式 = "both"

        self.根窗口.title("校园网登录器")
        self.根窗口.geometry("430x720")
        self.根窗口.resizable(False, False)
        self.根窗口.configure(fg_color=_背景色)
        # 标题栏与任务栏使用软件图标（.ico 随 exe 打包）
        try:
            self.根窗口.iconbitmap(_资源路径("软件图标.ico"))
        except Exception:
            pass  # 图标缺失时用默认样式，不影响功能

        # ===== 顶部标题 =====
        头部 = ctk.CTkFrame(根窗口, fg_color="transparent")
        头部.pack(pady=(8, 4))
        try:
            图标图 = Image.open(_资源路径("软件图标.ico")).convert("RGBA").resize((44, 44))
            self._图标 = ctk.CTkImage(light_image=图标图, dark_image=图标图, size=(44, 44))
            ctk.CTkLabel(头部, image=self._图标, text="").pack(side="left", padx=(0, 10))
        except Exception:
            pass
        标题块 = ctk.CTkFrame(头部, fg_color="transparent")
        标题块.pack(side="left")
        ctk.CTkLabel(标题块, text="韩师校园网", text_color=_主文字色, height=24,
                     font=("Microsoft YaHei UI", 18, "bold")).pack(anchor="w")
        ctk.CTkLabel(标题块, text="校园网认证 · VPN 认证 · 自动登录", text_color=_次文字色,
                     height=18, font=("Microsoft YaHei UI", 10)).pack(anchor="w")

        # 右上角外观切换（跟随系统 → 浅色 → 深色 循环）
        self.外观按钮 = ctk.CTkButton(
            根窗口, width=82, height=26, corner_radius=8, border_width=0,
            fg_color="transparent", hover_color=_次要按钮底色, text_color=_主蓝,
            font=("Microsoft YaHei UI", 10),
            text="外观：" + _外观名称.get(self._外观, "自动"),
            command=self.切换外观)
        self.外观按钮.place(relx=1.0, x=-12, y=14, anchor="ne")

        # ===== 卡片一：校园网登录 =====
        卡1 = ctk.CTkFrame(根窗口, fg_color=_卡片色, corner_radius=16)
        卡1.pack(fill="x", padx=16, pady=(4, 0))
        内容1 = ctk.CTkFrame(卡1, fg_color="transparent")
        内容1.pack(fill="x", padx=14, pady=8)

        标题行1 = ctk.CTkFrame(内容1, fg_color="transparent")
        标题行1.pack(fill="x")
        ctk.CTkLabel(标题行1, text="校园网登录", text_color=_主文字色,
                     font=("Microsoft YaHei UI", 14, "bold")).pack(side="left")
        ctk.CTkLabel(标题行1, text="Dr.COM · rz.hstc.edu.cn", text_color=_次文字色,
                     font=("Microsoft YaHei UI", 10)).pack(side="right")

        self.账号输入框 = ctk.CTkEntry(
            内容1, height=38, corner_radius=10, fg_color=_输入底色,
            border_color=_输入边框, border_width=1,
            placeholder_text="校园网账号（12 位学号）",
            placeholder_text_color=_占位色, text_color=_主文字色,
            font=("Microsoft YaHei UI", 13))
        self.账号输入框.pack(fill="x", pady=(8, 6))

        self.密码输入框 = ctk.CTkEntry(
            内容1, height=38, corner_radius=10, fg_color=_输入底色,
            border_color=_输入边框, border_width=1, show="•",
            placeholder_text="校园网密码（含特殊符号）",
            placeholder_text_color=_占位色, text_color=_主文字色,
            font=("Microsoft YaHei UI", 13))
        self.密码输入框.pack(fill="x")

        # 实时校验提示（始终占一行，避免出现/消失时界面跳动）
        self.校验标签 = ctk.CTkLabel(内容1, text="", text_color=_失败色, anchor="w",
                                     height=18, font=("Microsoft YaHei UI", 11))
        self.校验标签.pack(fill="x", pady=(4, 0))

        按钮行1 = ctk.CTkFrame(内容1, fg_color="transparent")
        按钮行1.pack(fill="x", pady=(8, 0))
        按钮行1.grid_columnconfigure(0, weight=1)
        按钮行1.grid_columnconfigure(1, weight=1)
        self.保存按钮 = ctk.CTkButton(
            按钮行1, text="保存凭证", height=38, corner_radius=10,
            fg_color=_次要按钮底色, hover_color=_次要按钮深, text_color=_主蓝,
            font=("Microsoft YaHei UI", 13, "bold"), command=self.保存凭证)
        self.保存按钮.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        self.登录按钮 = ctk.CTkButton(
            按钮行1, text="立即登录", height=38, corner_radius=10,
            fg_color=_主蓝, hover_color=_主蓝深, text_color=_白,
            font=("Microsoft YaHei UI", 13, "bold"), command=self.开始登录)
        self.登录按钮.grid(row=0, column=1, sticky="ew", padx=(5, 0))

        # 登录进度（初始隐藏，登录时显示）
        self.进度框架 = ctk.CTkFrame(内容1, fg_color="transparent")
        self.进度条 = ctk.CTkProgressBar(self.进度框架, height=4, corner_radius=2,
                                         progress_color=_主蓝, fg_color=_分隔色,
                                         mode="indeterminate", indeterminate_speed=1.2)
        self.进度条.pack(fill="x", pady=(10, 4))
        self.进度条.set(0)
        self.状态标签 = ctk.CTkLabel(self.进度框架, text="", text_color=_次文字色,
                                     font=("Microsoft YaHei UI", 11))
        self.状态标签.pack()

        # ===== 卡片二：VPN 认证（Panabit 上网验证，与校园网密码不同） =====
        卡2 = ctk.CTkFrame(根窗口, fg_color=_卡片色, corner_radius=16)
        卡2.pack(fill="x", padx=16, pady=(6, 0))
        内容2 = ctk.CTkFrame(卡2, fg_color="transparent")
        内容2.pack(fill="x", padx=14, pady=8)

        标题行2 = ctk.CTkFrame(内容2, fg_color="transparent")
        标题行2.pack(fill="x")
        ctk.CTkLabel(标题行2, text="VPN 认证", text_color=_主文字色,
                     font=("Microsoft YaHei UI", 14, "bold")).pack(side="left")
        ctk.CTkLabel(标题行2, text="Panabit · rz1.hstc.edu.cn", text_color=_次文字色,
                     font=("Microsoft YaHei UI", 10)).pack(side="right")

        self.VPN密码输入框 = ctk.CTkEntry(
            内容2, height=38, corner_radius=10, fg_color=_输入底色,
            border_color=_输入边框, border_width=1, show="•",
            placeholder_text="VPN 认证密码（与校园网密码不同）",
            placeholder_text_color=_占位色, text_color=_主文字色,
            font=("Microsoft YaHei UI", 13))
        self.VPN密码输入框.pack(fill="x", pady=(8, 4))

        # VPN 账号密码获取提示（账号为学号，密码来源见智慧韩师通知）
        ctk.CTkLabel(
            内容2,
            text="账号为学号；密码见智慧韩师通知「学术资源访问权限申请」：\n审批通过后在 scholar.edu.cn 点「忘记密码」设置（与校园网密码不同）",
            text_color=_次文字色, anchor="w", justify="left", wraplength=346,
            font=("Microsoft YaHei UI", 10)).pack(fill="x", pady=(0, 6))

        self.VPN登录按钮 = ctk.CTkButton(
            内容2, text="登录 VPN 认证", height=38, corner_radius=10,
            fg_color=_主蓝, hover_color=_主蓝深, text_color=_白,
            font=("Microsoft YaHei UI", 13, "bold"), command=self.开始VPN登录)
        self.VPN登录按钮.pack(fill="x")

        self.VPN状态标签 = ctk.CTkLabel(内容2, text="", text_color=_次文字色, anchor="w",
                                        height=18, font=("Microsoft YaHei UI", 11))
        self.VPN状态标签.pack(fill="x", pady=(4, 0))

        # ===== 卡片三：自启动方式 =====
        卡3 = ctk.CTkFrame(根窗口, fg_color=_卡片色, corner_radius=16)
        卡3.pack(fill="x", padx=16, pady=(6, 0))
        内容3 = ctk.CTkFrame(卡3, fg_color="transparent")
        内容3.pack(fill="x", padx=14, pady=8)

        标题行3 = ctk.CTkFrame(内容3, fg_color="transparent")
        标题行3.pack(fill="x")
        ctk.CTkLabel(标题行3, text="自启动", text_color=_主文字色,
                     font=("Microsoft YaHei UI", 14, "bold")).pack(side="left")
        self.自启状态标签 = ctk.CTkLabel(标题行3, text="", text_color=_次文字色,
                                         font=("Microsoft YaHei UI", 11))
        self.自启状态标签.pack(side="right")

        ctk.CTkLabel(内容3, text="开机/联网/唤醒自动认证，每 10 分钟静默重连；手动仅保存",
                     text_color=_次文字色, anchor="w", height=18,
                     font=("Microsoft YaHei UI", 10)).pack(fill="x", pady=(2, 0))

        模式网格 = ctk.CTkFrame(内容3, fg_color="transparent")
        模式网格.pack(fill="x", pady=(8, 0))
        模式网格.grid_columnconfigure(0, weight=1)
        模式网格.grid_columnconfigure(1, weight=1)
        self._模式按钮 = {}
        for 序号, (键, 显示名) in enumerate(_自启模式列表):
            列 = 序号 % 2
            行 = 序号 // 2
            按钮 = ctk.CTkButton(
                模式网格, text=显示名, height=34, corner_radius=9,
                font=("Microsoft YaHei UI", 12, "bold"),
                command=lambda k=键: self.选择自启模式(k))
            按钮.grid(row=行, column=列, sticky="ew",
                      padx=(0, 4) if 列 == 0 else (4, 0),
                      pady=(0, 6) if 行 == 0 else 0)
            self._模式按钮[键] = 按钮
        self._刷新模式按钮()

        # ===== 底部：赞赏码 + 反馈 / 开源 / 免责声明 / 手机版 =====
        底部框架 = ctk.CTkFrame(根窗口, fg_color="transparent")
        底部框架.pack(fill="x", padx=18, pady=(4, 4))
        try:
            赞赏图 = Image.open(_资源路径("赞赏码.jpg"))
            # 原图 902×698：中部为正方形识别图案，底部为黑底配文区。
            # 裁出识别图案（含四周白边），保证按正方形缩放时扫码图案完整占满不变形
            赞赏图 = 赞赏图.crop((220, 68, 676, 524))
            self.赞赏码图 = ctk.CTkImage(light_image=赞赏图, dark_image=赞赏图,
                                         size=(84, 84))
            ctk.CTkLabel(底部框架, image=self.赞赏码图, text="").pack(side="left")
        except Exception:
            # 图片缺失不影响使用（源码运行场景），显示占位文字
            ctk.CTkLabel(底部框架, text="（赞赏码图片缺失）",
                         text_color=_主蓝).pack(side="left")

        链接列 = ctk.CTkFrame(底部框架, fg_color="transparent")
        链接列.pack(side="left", padx=(12, 0), fill="x", expand=True)

        反馈链接 = ctk.CTkLabel(链接列, text="赞赏支持 · GitHub 问题反馈",
                               text_color=_主蓝, cursor="hand2", anchor="w",
                               font=("Microsoft YaHei UI", 11, "underline"))
        反馈链接.pack(anchor="w")
        反馈链接.bind("<Button-1>", lambda 事件: webbrowser.open(_反馈地址))

        开源链接 = ctk.CTkLabel(
            链接列, text="开源地址：github.com/Agoin-314260/HSTC-Campus-Login-and-ScholarTools",
            text_color=_主蓝, cursor="hand2", anchor="w", justify="left", wraplength=290,
            font=("Microsoft YaHei UI", 9, "underline"))
        开源链接.pack(anchor="w", pady=(4, 0))
        开源链接.bind("<Button-1>", lambda 事件: webbrowser.open(_开源地址))

        链接行 = ctk.CTkFrame(链接列, fg_color="transparent")
        链接行.pack(anchor="w", pady=(5, 0))
        免责链接 = ctk.CTkLabel(链接行, text="免责声明", text_color=_主蓝,
                               cursor="hand2", font=("Microsoft YaHei UI", 10, "underline"))
        免责链接.pack(side="left")
        免责链接.bind("<Button-1>", lambda 事件: self.显示免责声明())
        ctk.CTkLabel(链接行, text="  |  ", text_color=_占位色,
                     font=("Microsoft YaHei UI", 10)).pack(side="left")
        手机版链接 = ctk.CTkLabel(链接行, text="手机版（Android）", text_color=_主蓝,
                                 cursor="hand2", font=("Microsoft YaHei UI", 10, "underline"))
        手机版链接.pack(side="left")
        手机版链接.bind("<Button-1>", lambda 事件: webbrowser.open(_手机版地址))

        # ===== 事件绑定 =====
        self.账号输入框.bind("<KeyRelease>", self.实时校验)
        self.密码输入框.bind("<KeyRelease>", self.实时校验)

        # ===== 启动初始化 =====
        self.初始化凭证()
        self.刷新自启状态()

    # ---------- 外观切换 ----------

    def 切换外观(self):
        """循环切换外观：跟随系统 → 浅色 → 深色"""
        顺序 = ["system", "light", "dark"]
        try:
            下一 = 顺序[(顺序.index(self._外观) + 1) % len(顺序)]
        except ValueError:
            下一 = "system"
        self._外观 = 下一
        try:
            凭证存储.保存外观模式(下一)
        except Exception:
            pass
        # 冻结重绘 → 统一切换配色 → 恢复并一次性重绘，避免切换时短暂闪出黑块
        已冻结 = _冻结窗口重绘(self.根窗口)
        try:
            应用外观(下一)
            self.外观按钮.configure(text="外观：" + _外观名称.get(下一, "自动"))
            self.根窗口.update()
        except Exception:
            pass
        finally:
            _恢复窗口重绘(self.根窗口, 已冻结)

    # ---------- 免责声明弹窗 ----------

    def 显示免责声明(self):
        """弹出免责声明与使用须知（可滚动查看）"""
        已有 = getattr(self, "_免责弹窗", None)
        if 已有 is not None:
            try:
                if 已有.winfo_exists():
                    已有.focus()
                    return
            except Exception:
                pass
        弹窗 = ctk.CTkToplevel(self.根窗口)
        self._免责弹窗 = 弹窗
        弹窗.title("免责声明与使用须知")
        弹窗.geometry("480x440")
        弹窗.configure(fg_color=_背景色)
        弹窗.resizable(True, True)
        try:
            弹窗.transient(self.根窗口)
        except Exception:
            pass
        标题 = ctk.CTkLabel(弹窗, text="免责声明与使用须知", text_color=_主文字色,
                            font=("Microsoft YaHei UI", 15, "bold"))
        标题.pack(pady=(14, 8))
        文本框 = ctk.CTkTextbox(弹窗, wrap="word", corner_radius=12,
                               fg_color=_卡片色, text_color=_主文字色,
                               font=("Microsoft YaHei UI", 12))
        文本框.pack(padx=16, pady=(0, 10), fill="both", expand=True)
        文本框.insert("1.0", _免责声明文本)
        文本框.configure(state="disabled")
        ctk.CTkButton(弹窗, text="我知道了", width=140, height=38, corner_radius=10,
                      fg_color=_主蓝, hover_color=_主蓝深, text_color=_白,
                      font=("Microsoft YaHei UI", 13, "bold"),
                      command=弹窗.destroy).pack(pady=(0, 14))
        try:
            弹窗.grab_set()
        except Exception:
            pass

    # ---------- 凭证初始化与迁移 ----------

    def 初始化凭证(self):
        """启动时加载凭证：优先自动迁移旧版凭证，否则显示已保存状态"""
        if not 凭证存储.凭证已存在() and 凭证存储.旧凭证存在():
            凭证 = 凭证存储.读取凭证()  # 内部自动执行旧凭证迁移
            if 凭证:
                self._显示已保存状态()
                self.校验标签.configure(
                    text="已自动迁移旧版凭证，可直接点击登录", text_color=_成功色)
                return
            self.校验标签.configure(
                text="旧版凭证迁移失败，请重新输入并保存", text_color=_失败色)
            return
        if 凭证存储.凭证已存在():
            self._显示已保存状态()
        if 凭证存储.VPN凭证已存在():
            self.VPN密码输入框.delete(0, "end")
            self.VPN密码输入框.insert(0, _VPN密码占位)
            self.VPN状态标签.configure(text="VPN 认证密码已保存", text_color=_次文字色)

    def _显示已保存状态(self):
        """账号框显示真实账号，密码框保持隐藏"""
        凭证 = 凭证存储.读取凭证()
        if not 凭证:
            return
        self.账号输入框.delete(0, "end")
        self.账号输入框.insert(0, 凭证[0])
        self.密码输入框.delete(0, "end")
        self.密码输入框.insert(0, _密码占位)
        self.校验标签.configure(text="凭证已保存，请点击登录按钮", text_color=_成功色)

    def _已保存账号(self):
        """读取已保存的账号，未保存返回 None"""
        凭证 = 凭证存储.读取凭证()
        return 凭证[0] if 凭证 else None

    # ---------- 输入校验 ----------

    def 校验账号格式(self, 账号):
        return len(账号) == 12 and 账号.isdigit()

    def 实时校验(self, 事件=None):
        账号 = self.账号输入框.get()
        self.账号输入框.configure(
            border_color=_成功色 if self.校验账号格式(账号) else _失败色)
        if 账号 and not self.校验账号格式(账号):
            self.校验标签.configure(text="✖ 账号需要12位数字", text_color=_失败色)

    # ---------- 保存凭证 ----------

    def 保存凭证(self):
        账号 = self.账号输入框.get()
        密码 = self.密码输入框.get()
        if 密码 == _密码占位:
            if 账号 == self._已保存账号():
                messagebox.showinfo("提示", "凭证已保存过，无需重复保存")
            else:
                messagebox.showwarning("保存失败", "账号已修改，请输入该账号的密码")
            return
        if not self.校验账号格式(账号):
            messagebox.showwarning("保存失败", "账号必须为12位纯数字")
            return
        if not 密码:
            messagebox.showwarning("保存失败", "密码不能为空")
            return
        try:
            凭证存储.保存凭证(账号, 密码)
        except Exception as 错误:
            messagebox.showerror("保存异常", "加密存储失败：{}".format(错误))
            return
        self._显示已保存状态()

    # ---------- 登录 ----------

    def 开始登录(self):
        账号 = self.账号输入框.get()
        密码 = self.密码输入框.get()
        if 密码 == _密码占位:
            # 密码未改动：直接用已保存凭证（账号必须也未被修改）
            if 账号 != self._已保存账号():
                messagebox.showwarning("登录失败", "账号已修改，请同时输入该账号的密码")
                return
            密码 = None  # 标记：线程内改用已保存凭证
        else:
            if not self.校验账号格式(账号):
                messagebox.showwarning("登录失败", "账号格式不正确（12位数字）")
                return
            if not 密码:
                messagebox.showwarning("登录失败", "请输入密码")
                return
        self._显示加载中("正在登录校园网……")
        # 账号密码在主线程取好再传入：Tkinter 控件只允许主线程访问，
        # 且避免校验后、线程启动前用户改动输入框导致校验被绕过
        threading.Thread(target=self._后台登录, args=(账号, 密码),
                         daemon=True).start()

    def _后台登录(self, 账号, 密码):
        try:
            if 密码 is None:
                # 密码框未改动：使用已保存的凭证
                凭证 = 凭证存储.读取凭证()
                if 凭证 is None:
                    self.根窗口.after(0, lambda: messagebox.showwarning(
                        "登录失败", "未找到已保存的凭证，请输入账号密码并保存"))
                    return
                账号, 密码 = 凭证

            结果, 说明 = 登录核心.登录(账号, 密码)

            # 按结果弹窗（在主线程中执行）
            if 结果 == 登录核心.成功:
                弹窗 = lambda: messagebox.showinfo("登录成功", 说明)
            elif 结果 == 登录核心.失败:
                弹窗 = lambda: messagebox.showerror("登录失败", 说明)
            else:  # 已在线 / 非校园网
                弹窗 = lambda: messagebox.showinfo("提示", 说明)
            self.根窗口.after(0, 弹窗)
        except Exception as 错误:
            消息 = "登录过程出错：{}".format(错误)
            self.根窗口.after(0, lambda: messagebox.showerror("登录异常", 消息))
        finally:
            self.根窗口.after(0, self._隐藏加载)

    def _显示加载中(self, 文本):
        self.进度框架.pack(fill="x")
        self.状态标签.configure(text=文本)
        self.进度条.start()
        self.登录按钮.configure(state="disabled")
        self.保存按钮.configure(state="disabled")

    def _隐藏加载(self):
        self.进度框架.pack_forget()
        self.进度条.stop()
        self.状态标签.configure(text="")
        self.登录按钮.configure(state="normal")
        self.保存按钮.configure(state="normal")

    # ---------- VPN 认证（Panabit） ----------

    def 开始VPN登录(self):
        账号 = self.账号输入框.get()
        密码 = self.VPN密码输入框.get()
        已存 = 凭证存储.读取VPN凭证()
        if 密码 == _VPN密码占位:
            # 密码未改动：直接用已保存的 VPN 凭证（账号必须一致）
            if 已存 is None:
                messagebox.showwarning("VPN 认证失败", "未找到已保存的 VPN 认证密码，请输入后重试")
                return
            if 账号 != 已存[0]:
                messagebox.showwarning("VPN 认证失败", "账号已修改，请输入该账号的 VPN 认证密码")
                return
            账号, 密码 = 已存
        else:
            if not self.校验账号格式(账号):
                messagebox.showwarning("VPN 认证失败", "账号格式不正确（12位数字）")
                return
            if not 密码:
                messagebox.showwarning("VPN 认证失败", "请输入 VPN 认证密码")
                return
        self.VPN状态标签.configure(text="正在认证 VPN……", text_color=_提示色)
        self.VPN登录按钮.configure(state="disabled")
        threading.Thread(target=self._后台VPN登录, args=(账号, 密码),
                         daemon=True).start()

    def _后台VPN登录(self, 账号, 密码):
        try:
            结果, 说明 = VPN认证核心.登录(账号, 密码)
            if 结果 in (VPN认证核心.成功, VPN认证核心.已在线):
                try:
                    凭证存储.保存VPN凭证(账号, 密码)
                except Exception:
                    pass  # 保存失败不影响本次认证结果

            def 更新():
                if 结果 == VPN认证核心.成功:
                    self.VPN状态标签.configure(text="VPN 认证成功", text_color=_成功色)
                    self.VPN密码输入框.delete(0, "end")
                    self.VPN密码输入框.insert(0, _VPN密码占位)
                    messagebox.showinfo("VPN 认证成功", 说明)
                elif 结果 == VPN认证核心.已在线:
                    self.VPN状态标签.configure(text="VPN 认证已在线", text_color=_成功色)
                    self.VPN密码输入框.delete(0, "end")
                    self.VPN密码输入框.insert(0, _VPN密码占位)
                    messagebox.showinfo("提示", 说明)
                else:
                    self.VPN状态标签.configure(text="VPN 认证失败", text_color=_失败色)
                    messagebox.showerror("VPN 认证失败", 说明)
                self.VPN登录按钮.configure(state="normal")

            self.根窗口.after(0, 更新)
        except Exception as 错误:
            消息 = "VPN 认证出错：{}".format(错误)

            def 异常更新():
                self.VPN状态标签.configure(text="VPN 认证失败", text_color=_失败色)
                self.VPN登录按钮.configure(state="normal")
                messagebox.showerror("VPN 认证异常", 消息)

            self.根窗口.after(0, 异常更新)

    # ---------- 自启动方式（后台线程执行，避免界面冻结） ----------

    def _刷新模式按钮(self):
        for 键, 按钮 in self._模式按钮.items():
            if 键 == self._自启模式:
                按钮.configure(fg_color=_主蓝, hover_color=_主蓝深, text_color=_白)
            else:
                按钮.configure(fg_color=_次要按钮底色, hover_color=_次要按钮深, text_color=_主蓝)

    def _锁定模式按钮(self, 是否锁定):
        for 按钮 in self._模式按钮.values():
            按钮.configure(state="disabled" if 是否锁定 else "normal")

    def 选择自启模式(self, 模式):
        if 模式 == self._自启模式:
            return
        self._自启模式 = 模式
        self._刷新模式按钮()
        self._锁定模式按钮(True)
        self.自启状态标签.configure(text="正在应用……", text_color=_提示色)
        threading.Thread(target=self._后台应用自启模式, args=(模式,), daemon=True).start()

    def _后台应用自启模式(self, 模式):
        try:
            if 模式 == "manual":
                if 自启动管理.是否已设置():
                    结果 = 自启动管理.取消自启动()
                else:
                    结果 = (True, "已切换为手动模式（不设置自启动）")
            else:
                结果 = 自启动管理.设置自启动()
            if 结果[0]:
                凭证存储.保存自启动模式(模式)
        except Exception as 错误:
            结果 = (False, "操作出错：{}".format(错误))
        self.根窗口.after(0, lambda: self._结束应用自启模式(模式, 结果))

    def _结束应用自启模式(self, 模式, 结果):
        成功, 说明 = 结果
        self._锁定模式按钮(False)
        if 成功:
            messagebox.showinfo("自启动已更新", 说明)
        else:
            messagebox.showerror("设置失败", 说明)
            # 应用失败：回退到已保存的方式
            try:
                self._自启模式 = 凭证存储.读取自启动模式()
            except Exception:
                self._自启模式 = "manual"
            if self._自启模式 not in [键 for 键, _ in _自启模式列表]:
                self._自启模式 = "both"
            self._刷新模式按钮()
        self.刷新自启状态()

    def 刷新自启状态(self):
        """后台查询自启动状态（schtasks 查询较慢，不阻塞界面）"""
        threading.Thread(target=self._后台刷新自启状态, daemon=True).start()

    def _后台刷新自启状态(self):
        已设置 = 自启动管理.是否已设置()
        try:
            模式 = 凭证存储.读取自启动模式()
        except Exception:
            模式 = "both"

        def 名称():
            for 键, 显示名 in _自启模式列表:
                if 键 == 模式:
                    return 显示名
            return "两者都启动"

        def 更新状态():
            if 已设置:
                self.自启状态标签.configure(text="已开启 · " + 名称(), text_color=_成功色)
            else:
                self.自启状态标签.configure(text="未设置（手动）", text_color=_次文字色)

        self.根窗口.after(0, 更新状态)


def 启动界面():
    """程序入口：创建并运行主窗口"""
    模式 = "system"
    try:
        模式 = 凭证存储.读取外观模式()
    except Exception:
        pass
    应用外观(模式)
    ctk.set_default_color_theme("blue")
    根窗口 = ctk.CTk()
    登录界面(根窗口)
    根窗口.mainloop()


if __name__ == "__main__":
    启动界面()
