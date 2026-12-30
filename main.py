# -*- coding: utf-8 -*-
"""
校园网登录器（电脑版）主程序

用法：
  校园网登录器.exe           打开图形界面（配置凭证、手动登录、管理自启动）
  校园网登录器.exe --silent  静默模式：后台自动登录校园网（已保存 VPN 密码时
                              一并登录 VPN 认证），完成即退出，不占后台
                             （由自启动任务计划在登录/联网/休眠唤醒时触发；
                              所有结果都弹系统通知，失败后任务计划自动重试）
  校园网登录器.exe --silent --periodic
                             定时检测模式：每 10 分钟由「校园网自动检测」任务触发，
                             完全静默——不弹任何通知、不显示窗口、退出码恒为 0；
                             在线时什么都不做，掉线后后台自动重新登录
"""
import sys


def 静默登录(周期检测=False):
    """静默模式：读取凭证 → 自动登录校园网 →（若已保存 VPN 认证密码）登录 VPN 认证 → 退出。
    周期检测（--periodic，每 10 分钟定时触发）完全静默：所有通知函数为空操作，
    不加载通知模块，不弹任何通知，无论在线/掉线/重连成功或失败退出码都为 0，
    等下一轮继续检测；普通静默模式所有结果都弹系统通知，任一步骤失败退出码 1，
    由任务计划每分钟自动重试（最多 3 次）。"""
    import credential_storage as 凭证存储
    import login_core as 登录核心
    import panabit_core as VPN认证核心

    if 周期检测:
        # 周期检测：不加载通知模块（省内存、零弹窗），通知调用全部空操作
        def _提示(标题, 内容):
            pass

        def _成功通知(标题, 内容):
            pass
    else:
        import notifier as 系统通知

        def _提示(标题, 内容):
            系统通知.弹出通知(标题, 内容)

        def _成功通知(标题, 内容):
            系统通知.弹出成功通知(标题, 内容)

    # 自启动方式：both=两者都 / campus=仅校园网 / vpn=仅 VPN / manual=手动
    模式 = 凭证存储.读取自启动模式()
    是否校园网 = 模式 in ("both", "campus")
    是否VPN = 模式 in ("both", "vpn")
    合并通知 = (模式 == "both")  # 两者都启动时，校园网 + VPN 结果合并为一条通知
    退出码 = 0
    在校园网 = True

    校园结果 = None
    校园说明 = ""
    VPN结果 = None
    VPN说明 = ""

    # 1. 校园网认证（Dr.COM / CAS）
    if 是否校园网:
        凭证 = 凭证存储.读取凭证()
        if 凭证 is None:
            校园结果 = "缺凭证"
            校园说明 = "未找到已保存的账号密码，请打开软件重新保存"
            if not 合并通知:
                _提示("校园网登录失败", 校园说明)
            # 配置缺失不是瞬时故障：不重试；若同时启用了 VPN 认证则继续执行
        else:
            等待秒 = 0 if 周期检测 else 30
            校园结果, 校园说明 = 登录核心.登录(凭证[0], 凭证[1], 等待网络秒=等待秒)
            if 合并通知:
                if 校园结果 == 登录核心.失败:
                    退出码 = 1
            elif 校园结果 == 登录核心.失败:
                _提示("校园网登录失败", 校园说明)
                退出码 = 1
            elif 校园结果 == 登录核心.成功:
                _成功通知("校园网登录成功", 校园说明)
            else:  # 已在线 / 非校园网
                _提示("校园网登录提示", 校园说明)
            if 校园结果 == 登录核心.非校园网:
                在校园网 = False

    # 2. VPN 认证（Panabit 上网验证）
    if 是否VPN and 在校园网:
        VPN凭证 = 凭证存储.读取VPN凭证()
        if VPN凭证 is None:
            VPN结果 = "缺凭证"
            VPN说明 = "未找到已保存的 VPN 认证密码，请打开软件保存"
            if not 合并通知:
                _提示("VPN 认证失败", VPN说明)
            # 配置缺失：不重试
        else:
            try:
                VPN结果, VPN说明 = VPN认证核心.登录(VPN凭证[0], VPN凭证[1])
            except Exception as 错误:
                VPN结果, VPN说明 = VPN认证核心.失败, "VPN 认证出错：{}".format(错误)
            if 合并通知:
                if VPN结果 == VPN认证核心.失败:
                    退出码 = 1
            elif VPN结果 == VPN认证核心.失败:
                _提示("VPN 认证失败", VPN说明)
                退出码 = 1
            elif VPN结果 == VPN认证核心.成功:
                _成功通知("VPN 认证成功", VPN说明)
            else:  # 已在线
                _提示("VPN 认证提示", VPN说明)

    # 3. 「两者都启动」：把校园网 + VPN 认证的结果合并成一条系统通知
    if 合并通知:
        行列表 = []
        if 校园结果 is not None:
            行列表.append("校园网：" + 校园说明)
        if VPN结果 is not None:
            行列表.append("VPN 认证：" + VPN说明)
        if 行列表:
            内容 = "\n".join(行列表)
            有缺失 = (校园结果 == "缺凭证" or VPN结果 == "缺凭证")
            有成功 = (校园结果 == 登录核心.成功 or VPN结果 == VPN认证核心.成功)
            有失败 = (退出码 == 1)
            if 有失败 or 有缺失:
                _提示("校园网 / VPN 认证失败", 内容)
            elif 有成功:
                _成功通知("校园网 / VPN 认证成功", 内容)
            else:
                _提示("校园网 / VPN 认证提示", 内容)

    # 周期检测无论成功失败都以 0 退出，不触发任务计划重试，等 10 分钟后的下一轮
    sys.exit(0 if 周期检测 else 退出码)


def main():
    if "--silent" in sys.argv:
        静默登录(周期检测=("--periodic" in sys.argv))
    else:
        import ctypes
        try:
            # 高分屏适配：按系统 DPI 渲染，125%/150% 缩放下界面文字不模糊
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass  # 旧系统没有该 API，忽略即可
        from gui import 启动界面
        启动界面()


if __name__ == "__main__":
    main()
