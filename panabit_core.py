# -*- coding: utf-8 -*-
"""
VPN 认证核心模块（Panabit 上网验证，rz1.hstc.edu.cn）

与校园网 Dr.COM 认证（login_core.py，门户 rz.hstc.edu.cn）是两套独立系统：
账号相同、密码不同。只有这道认证通过，doh.scholar.work 等域名才不会被
网关劫持到 rz1 登录页，VPN 分流/学术访问才能正常使用。

协议（从页面 portal.js / panabit.js / crypto.js 还原，与 Android 版一致）：
  1. GET  http://doh.scholar.work/ 不跟随跳转，从网关 302 的 Location 里
     拿到本机会话参数 wlanuserip / clientmac / vlan；若未出现跳转说明已在线
  2. GET  /api?route=portal&action=load_portal_conf 取认证方式（auth1，默认 panabit）
  3. POST /api?route=webauth&action=user_login 提交认证：
     password 用 AES-ECB 零填充（密钥 Panabit@1024_key）后转十六进制；
     表单体 u8name=账号
  4. 返回 JSON：code=0 成功，其余为失败（msg 为 GBK 编码的提示）
"""
import re
from urllib.parse import parse_qs, quote, urlparse

import requests
from Crypto.Cipher import AES

# ===== 认证结果常量 =====
成功 = "成功"
已在线 = "已在线"
失败 = "失败"

_BASE = "http://rz1.hstc.edu.cn"
# 明文 HTTP 探测地址（逐个尝试）：未认证时被网关 302 到 rz1 并带上会话参数；
# 若某个地址连接被重置/超时（例如 doh.scholar.work 关闭 80 端口），换下一个继续探测
_检测地址列表 = [
    "http://doh.scholar.work/",
    "http://connect.rom.miui.com/generate_204",
    "http://www.msftconnecttest.com/connecttest.txt",
    "http://captive.apple.com/hotspot-detect.html",
]
_AES密钥 = b"Panabit@1024_key"
_请求头 = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"),
}

_AUTH1 = re.compile(r'"auth1"\s*:\s*"([^"]*)"')
_CODE = re.compile(r'"code"\s*:\s*(-?\d+)')
_MSG = re.compile(r'"msg"\s*:\s*"((?:[^"\\]|\\.)*)"')


def _pa_aes_encode(明文):
    """与页面 crypto.js 的 pa_aes_encode 一致：AES-ECB、零填充、十六进制小写输出"""
    if not 明文:
        return ""
    原始 = 明文.encode("utf-8")
    填充长度 = (16 - len(原始) % 16) % 16
    数据 = 原始 + b"\x00" * 填充长度
    加密器 = AES.new(_AES密钥, AES.MODE_ECB)
    return 加密器.encrypt(数据).hex()


def _从重定向取参数(地址):
    """解析 302 地址中的 wlanuserip / clientmac / vlan"""
    查询 = parse_qs(urlparse(地址).query)

    def 取(名):
        值 = 查询.get(名)
        return 值[0] if 值 else ""

    return 取("wlanuserip"), 取("clientmac"), 取("vlan")


def _反转义(文本):
    return 文本.replace("\\/", "/").replace('\\"', '"').replace("\\\\", "\\")


def 登录(账号, 密码):
    """执行 VPN 认证（Panabit），返回 (结果, 说明)。结果取值：成功 / 已在线 / 失败"""
    会话 = requests.Session()
    会话.headers.update(_请求头)

    # 1. 探测网关是否拦截：未通过认证时会 302 到 rz1；已通过则不再跳转
    局域网IP = ""
    客户端MAC = ""
    虚拟局域网 = ""
    出现跳转 = False
    有响应 = False
    for 地址 in _检测地址列表:
        try:
            探测 = 会话.get(地址, timeout=5, allow_redirects=False)
        except requests.exceptions.Timeout:
            continue
        except requests.exceptions.RequestException:
            continue
        有响应 = True
        if 探测.status_code in (301, 302, 303, 307, 308):
            局域网IP, 客户端MAC, 虚拟局域网 = _从重定向取参数(探测.headers.get("Location", ""))
            if 局域网IP and 客户端MAC:
                出现跳转 = True
                break
            # 有跳转但没带会话参数（可能是别的跳转），继续试下一个探测地址
            continue
        # 正常响应（200/204 等）：未被网关拦截，说明已通过认证
        break
    if not 出现跳转:
        if 有响应:
            # 没有出现网关 302 跳转（或缺少会话参数）：说明当前已通过认证，
            # 直接返回已在线，避免用空 MAC 重复登录反而把已有会话顶掉
            return 已在线, "VPN 认证已在线，无需重复登录"
        return 失败, "无法访问认证检测页，请确认已连接校园网（WiFi / 网线）后重试"

    # 2. 读取认证策略（认证方式 auth1 与网关识别到的来源 IP）
    try:
        策略响应 = 会话.get(
            _BASE + "/api?route=portal&action=load_portal_conf"
            + "&ip=" + quote(局域网IP) + "&vlan=" + quote(虚拟局域网)
            + "&mac=" + quote(客户端MAC) + "&device=mobile",
            timeout=8,
        )
        策略文本 = 策略响应.content.decode("gbk", errors="replace")
    except requests.exceptions.Timeout:
        return 失败, "请求超时，请确认已连接校园网后重试"
    except requests.exceptions.RequestException:
        return 失败, "无法连接 VPN 认证网关 rz1.hstc.edu.cn，请确认已连接校园网后重试"

    认证方式 = "panabit"
    匹配 = _AUTH1.search(策略文本)
    if 匹配 and 匹配.group(1):
        认证方式 = 匹配.group(1)

    # 3. 提交认证（密码 AES 加密；msg 为 GBK 编码）
    try:
        加密密码 = _pa_aes_encode(密码)
        提交地址 = (
            _BASE + "/api?route=webauth&action=user_login"
            + "&auth_type=" + quote(认证方式)
            + "&ip=" + quote(局域网IP)
            + "&mac=" + quote(客户端MAC)
            + "&code="
            + "&username=" + quote(账号)
            + "&password=" + quote(加密密码)
            + "&remember_me=0"
        )
        表单体 = ("u8name=" + quote(账号)).encode("utf-8")
        响应 = 会话.post(
            提交地址, data=表单体, timeout=10,
            headers={
                "Content-Type": "application/x-www-form-urlencoded; charset=GB2312",
                "Referer": _BASE + "/",
            },
        )
        响应文本 = 响应.content.decode("gbk", errors="replace")
    except requests.exceptions.Timeout:
        return 失败, "请求超时，请确认已连接校园网后重试"
    except requests.exceptions.RequestException:
        return 失败, "VPN 认证请求失败，请确认已连接校园网后重试"

    # 4. 解析结果
    返回码 = None
    码匹配 = _CODE.search(响应文本)
    if 码匹配:
        返回码 = int(码匹配.group(1))
    消息 = ""
    消息匹配 = _MSG.search(响应文本)
    if 消息匹配:
        消息 = _反转义(消息匹配.group(1))

    if 返回码 == 0:
        if 消息:
            return 成功, "VPN 认证成功（{}）".format(消息)
        return 成功, "VPN 认证成功"
    if "NEXIST" in 消息:
        return 失败, "账号不存在（NEXIST）"
    if "INV_NAMEORPWD" in 消息:
        return 失败, "账号或密码错误（INV_NAMEORPWD）"
    if not 消息:
        return 失败, "认证失败（code {}）".format(返回码)
    return 失败, 消息


if __name__ == "__main__":
    # 自测：AES 结果应与页面 crypto.js 一致；并检查当前是否已在线
    print("AES 自检：", _pa_aes_encode("test123"))
    print("探测状态：", 登录("", "")[1] if False else "跳过（需真实账号密码才可登录）")
