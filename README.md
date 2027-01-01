# 校园网登录器（电脑版）

韩山师范学院校园网自动登录 + VPN 认证（Panabit）工具。单文件 exe，开机/联网自动认证，并每 10 分钟完全静默检测、掉线自动重连；账号密码用 Windows DPAPI 加密保存在本机注册表——不落盘、不上传、换电脑解不开。

> 手机版（Android 免 root）已发布：[Agoin-314260/HSTC-Android-Login-and-ScholarTools](https://github.com/Agoin-314260/HSTC-Android-Login-and-ScholarTools)（校园网登录 + Panabit VPN 认证 + Scholar DNS 分流）。

## 功能

- **一键登录**：保存账号密码后，点一下即可完成校园网认证
- **VPN 认证（Panabit）**：校园网认证之外还有一道独立的出口上网验证（`rz1.hstc.edu.cn`，学号相同、密码不同）；在界面「VPN 认证」处填写 VPN 认证密码即可一键认证，通过后 `doh.scholar.work` 等才不会被网关劫持，配合手机版/自建分流才能正常访问学术站点。静默模式下若保存过 VPN 密码也会自动认证
- **自启动方式可选**：在界面「自启动」卡片中选择：两者都启动 / 仅校园网登录 / 仅 VPN 登录 / 手动（不自动，只保存账号密码）。开机（延迟 5 秒）、断网重连、睡眠/休眠唤醒、锁屏解锁时按所选方式自动静默认证；同时创建「校园网自动检测」任务每 10 分钟静默检测一次：完全静默（不加载通知模块、任何结果都不弹通知、不显示窗口），在线时不做任何操作，掉线后后台自动重连，实现长期在线；后台认证全程不弹任何系统通知（事件触发与定时检测均静默，不加载通知模块），登录结果仅在界面手动登录时于窗口内显示；事件触发失败后每分钟自动重试（最多 3 次），周期检测失败不重试、等下一轮
- **明暗外观适配**：界面右上角一键切换 自动（跟随系统）/ 浅色 / 深色，选择会记住，重启后保持
- **凭证保密**：账号密码经 DPAPI 加密（绑定本机当前 Windows 用户）存于注册表，磁盘上不产生任何凭证文件
- **免管理员**：自启动通过任务计划实现，普通权限即可设置
- **高分屏适配**：125% / 150% 缩放比例下界面文字清晰不模糊
- **赞赏与反馈**：界面底部内置赞赏码，遇到问题可打赏备注反馈或到 [GitHub Issues](../../issues) 提交
- **轻量检测（事件 + 定时）**：开机/联网/唤醒/解锁事件与每 10 分钟定时检测都先由随包内置的原生检测器（`校园网检测器.exe`，纯 Rust、约 228KB、无控制台）并行毫秒级探测：在线时直接退出，不启动主程序、不闪窗口、不占后台，玩游戏无感；只有掉线时才隐藏启动主程序重新认证
- **小而精**：登录完成即退出，不常驻后台

## 下载使用

从 [Releases](../../releases) 下载 `HSTC-CampusLogin.exe`（即校园网登录器，GitHub 附件不支持中文文件名），双击运行：

1. 输入校园网账号（12 位数字）和密码，点击「保存凭证」
2. 需要 VPN 分流时：在下方「VPN 认证」输入 **VPN 认证密码**（账号为学号、密码与校园网密码不同，获取方式见界面输入框下方提示：登录智慧韩师 → 服务中心 →「学术资源访问权限申请」→ 立即申请，审批通过后在 scholar.edu.cn 点「忘记密码」设置），点击「登录 VPN 认证」，成功后自动加密保存
3. 在「自启动」卡片选择自动登录方式：
   - **两者都启动**：开机/联网/唤醒时先登录校园网，再登录 VPN 认证；每 10 分钟静默检测，掉线后台自动重连
   - **仅校园网登录**：只自动登录校园网
   - **仅 VPN 登录**：只自动登录 VPN 认证（前提是已保存 VPN 认证密码）
   - **手动（不自动）**：只保存账号密码，不设置任务计划，需要时自己点「立即登录 / 登录 VPN 认证」

   选择前三种方式都会同时创建 `校园网自动登录`（事件触发）与 `校园网自动检测`（每 10 分钟、完全静默、掉线自动重连）两个任务计划；选「手动」则两个都不创建。
4. 右上角「外观」可切换 自动 / 浅色 / 深色
5. 也可以随时直接点「立即登录」「登录 VPN 认证」手动认证

> exe 为单文件绿色软件，可放任意目录；换电脑使用时需重新输入一次账号密码（凭证绑定本机的安全设计）。

## 从源码运行

```bash
pip install -r requirements.txt

python main.py            # 图形界面
python main.py --silent            # 静默登录（事件触发用；成功/已在线/非校园网/未保存凭证退出码 0，失败 1）
python main.py --silent --periodic # 定时检测（每 10 分钟；完全静默零通知，退出码恒为 0，掉线自动重连）
```

要求 Python 3.9+、Windows 10/11；编译轻量检测器需要 Rust 工具链（rustc）。

## 打包 exe

```bash
rustc -O -C strip=symbols -o 校园网检测器.exe 检测器.rs
pyinstaller --onefile --windowed --name 校园网登录器 --icon 软件图标.ico --add-data "赞赏码.jpg;." --add-data "通知图标.png;." --add-data "软件图标.ico;." --add-data "校园网检测器.exe;." main.py
```

打包产物在 `dist\校园网登录器.exe`，单独复制到任意文件夹即可使用。exe 文件、窗口标题栏、任务栏均显示软件图标。

## 工作原理（登录实现方法）

登录核心为 `login_core.py`，模拟浏览器完成韩师 CAS 统一认证，全流程如下：

### 1. 校园网环境检测

访问校内地址 `rz.hstc.edu.cn`，3 秒内可达即视为在校园网内；不在校园网则直接退出，不做无谓请求。静默模式下刚唤醒或刚联网时网络可能还没就绪，会在 30 秒内每隔几秒重试检测，仍不可达才判定为不在校园网。

### 2. 采集本机网络信息

- **本机内网 IP**：UDP 连接法获取（向 8.8.8.8 发起连接但不真正发包）
- **MAC 地址**：`uuid.getnode()` 取 12 位小写
- **默认网关**：解析 `route print` 路由表（兼容中英文系统的「在链路上 / On-link」字样）
- **接入点名称**：按网关查表映射（如 `192.168.2.33 → CORE-RG-N18012`）

### 3. 构造 CAS 登录地址

把 `IP|MAC|网关|接入点` 拼成 state 串并 Base64 编码，附在门户地址后作为 `service` 参数，得到完整的 CAS 登录地址（`hscas.hstc.edu.cn/cas/login?service=...`）。

### 4. 提交认证表单

1. GET 登录页，正则提取隐藏域中的 `execution` 标识（会话一次性令牌）
2. GET `/cas/jwt/publicKey` 获取 CAS 公钥，密码用 **RSA（PKCS1_v1_5）加密** 后 Base64 编码，加 `__RSA__` 前缀（与服务器约定一致），明文密码不出本机内存
3. POST 提交表单（username / password / execution 等）

### 5. 按返回页标题判定结果

| 返回页标题 | 判定 |
|---|---|
| 认证成功页 | 登录成功 |
| 信息页 | 已在线，无需重复登录 |
| HTTP 401 | 账号或密码错误 |
| 其他 | 认证异常 |

所有请求均带超时，不会无限卡死；后台静默模式（事件触发与定时检测）均不弹任何系统通知，事件触发失败时任务计划自动重试（最多 3 次）。

### VPN 认证（Panabit 上网验证，rz1.hstc.edu.cn）

与校园网 Dr.COM 认证是两套独立系统（账号相同、密码不同）。`panabit_core.py` 模拟页面 `portal.js` / `crypto.js` 完成认证：

1. **探测网关**：依次访问多个明文 HTTP 检测地址（`http://doh.scholar.work/` → `http://connect.rom.miui.com/generate_204` → `http://www.msftconnecttest.com/connecttest.txt` → `http://captive.apple.com`），不跟随跳转；某个地址连接被重置或超时自动换下一个，全部不可达才提示无法访问认证检测页。未通过认证时网关会 302 到 `rz1.hstc.edu.cn?wlanuserip=…&clientmac=…&vlan=…`；返回正常响应（200/204）说明已在线，直接返回
2. **读认证策略**：`/api?route=portal&action=load_portal_conf` 取认证方式 `auth1`（默认 `panabit`）
3. **提交认证**：密码用 `pa_aes_encode` 加密（AES-ECB、零填充、密钥 `Panabit@1024_key`、十六进制输出），POST `/api?route=webauth&action=user_login…`（表单体 `u8name=账号`）
4. **解析结果**：返回 JSON `code=0` 成功；`NEXIST` 账号不存在；`INV_NAMEORPWD` 账号或密码错误

### 凭证安全

账号密码经 **Windows DPAPI** 加密（绑定本机当前 Windows 用户 + 附加熵）后存于注册表 `HKCU\Software\校园网登录器`（`凭证` 存校园网账号密码，`VPN密码` 存 VPN 认证密码，均分开加密；`自启动模式`、`外观模式` 为明文偏好设置，不含任何敏感信息），磁盘上不产生任何凭证文件；换电脑或换用户均无法解密，需重新输入。

自动登录通过 Windows 任务计划实现，均为普通权限，不占用后台：

- `校园网自动登录`：当前用户登录触发（延迟 5 秒等网络就绪）+ 网络连接变化触发 + 睡眠/休眠恢复触发（延迟 5 秒）+ 锁屏解锁触发（延迟 5 秒），执行轻量检测器（`校园网检测器.exe "主程序路径" event`）：在线直接退出不启动主程序；掉线才隐藏启动主程序 `--silent`（最多等 30 秒网络就绪）重新认证，全程不弹任何通知；登录失败时任务计划每分钟自动重试（最多 3 次）。
- `校园网自动检测`：每 10 分钟调用同一个轻量检测器（`%LOCALAPPDATA%\校园网登录器\校园网检测器.exe`，参数 `"主程序路径" periodic`）：4 个明文 HTTP 地址并行探测，在线（2xx/4xx/5xx）直接退出不启动主程序；检测到 3xx 跳转（被网关劫持）或探测失败但校内网关可达时，才隐藏启动主程序 `--silent --periodic` 重新认证（主程序同样不弹通知、退出码恒为 0）；全部探测失败且校内网关不可达（没联网）直接退出。全程无窗口、无控制台闪框、极低占用。

静默执行时按已保存的 `自启动模式` 决定登录校园网、VPN 认证或两者，选择「手动」则不创建这两个任务计划。

## 目录说明

| 文件 | 说明 |
|---|---|
| main.py | 入口：双击开 GUI，`--silent` 事件触发静默登录，`--silent --periodic` 定时静默检测重连 |
| gui.py | CustomTkinter 图形界面 |
| login_core.py | CAS 认证流程（校园网 Dr.COM） |
| panabit_core.py | VPN 认证流程（Panabit 上网验证，rz1.hstc.edu.cn） |
| credential_storage.py | DPAPI 加密 + 注册表存取（含旧版凭证自动迁移） |
| autostart_manager.py | 任务计划注册/查询/取消（`校园网自动登录` 事件触发 + `校园网自动检测` 每 10 分钟轻量静默检测，并负责释放检测器） |
| notifier.py | Windows 通知模块（保留备用；当前后台静默模式与定时检测均不加载、不弹任何通知） |
| 检测器.rs | 轻量定时检测器源码（纯 Rust 标准库，编译为 校园网检测器.exe） |
| 校园网检测器.exe | 轻量检测器（约 240KB，GUI 子系统无控制台；打包进主程序，设置自启动时释放到 `%LOCALAPPDATA%\校园网登录器` 供定时任务调用） |
| 赞赏码.jpg | 随 exe 打包的赞赏码图片（界面底部展示） |
| 软件图标.jpg / 软件图标.ico | 软件图标原图与多尺寸 ico（exe / 标题栏 / 任务栏） |
| 通知图标.png | 随 exe 打包的系统通知图标 |

## 相关链接

- 电脑版仓库：https://github.com/Agoin-314260/HSTC-Campus-Login-and-ScholarTools
- 手机版仓库（Android）：https://github.com/Agoin-314260/HSTC-Android-Login-and-ScholarTools
- 韩山师范学院官网：https://www.hstc.edu.cn/
- 学术资源导航门户：https://scholar.edu.cn/
- ScholarTool 官方使用说明：https://scholartool.scholar.edu.cn/
- 校园网 Dr.COM 认证门户：http://rz.hstc.edu.cn/
- VPN 认证（Panabit）门户：http://rz1.hstc.edu.cn/
- CAS 统一认证：https://hscas.hstc.edu.cn/cas/login

## 致谢

- **[HexBlank/HSTC-campus-login-android](https://github.com/HexBlank/HSTC-campus-login-android)**：韩师校园网 CAS 统一认证 + Dr.COM eportal 登录流程与「请求绑定 WiFi 网络」的做法参考了该项目，电脑版与手机版均在此基础上扩展与重写。
- **原桌面端 Scholar Tools（scholartools.exe）**：本项目的起点，手机版的域名分流思路、清单域名、DoH 接口与内嵌根证书（Scholar Root CA v1/v2）均来自该工具，手机端为免 root 移植实现。
- **[ScholarTool 官方使用说明](https://scholartool.scholar.edu.cn/)**：根证书安装与基础使用流程参考。
- **开源组件**：电脑版使用 [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter)、[PyInstaller](https://pyinstaller.org/)、[requests](https://requests.readthedocs.io/)、[pycryptodome](https://www.pycryptodome.org/)、[Pillow](https://python-pillow.org/)；手机版基于 Android 平台 `VpnService`、`ConnectivityManager` 网络绑定、`AndroidCAStore` 系统 CA 信任库实现，纯 Java 无第三方依赖。
- 感谢所有在真机上测试、反馈问题与建议的朋友。

## 免责声明

1. **仅限学习与个人正常使用**：本项目为个人学习网络编程与协议自动化（CAS / Dr.COM、Panabit、VpnService、DoH 等）而编写，仅供在遵守国家法律法规、学校校园网管理规定的前提下用于个人正常上网，**不得用于任何商业用途、非法用途或干扰校园网正常秩序的行为**。
2. **非学校官方项目**：本项目与韩山师范学院、校园网运营商及 Scholar 服务方均无任何关联，不代表任何官方立场；涉及的接口、域名、证书等均来自公开登录页面与官方客户端，若相关方要求，可随时停止分发或删除。
3. **账号与密码安全**：电脑版账号密码仅经 Windows DPAPI 加密（绑定本机当前 Windows 用户 + 附加熵）保存于本机注册表，手机版仅使用 Android Keystore AES-256-GCM 加密保存在本机并禁止备份；两端均不收集、不上传任何数据，不落盘凭证文件。请自行妥善保管账号密码，遵守学校关于校园网账号使用的规定，因账号外借、泄露、封禁等造成的后果由使用者自行承担。
4. **根证书提示（手机版）**：为访问中转节点，手机版需手动信任内置的 Scholar Root CA v1/v2。安装该证书后，访问相关中转站点时流量会经过中转节点，其证书持有者具备对相应流量进行解密的条件；请自行确认是否接受这一风险，重要站点只用 HTTPS 访问，不使用时建议在系统设置中移除该证书。
5. **服务可用性**：登录与分流依赖校园网认证网关（hscas CAS / 门户 rz.hstc.edu.cn）、VPN 认证网关（Panabit / rz1.hstc.edu.cn）、第三方 DoH 接口（doh.scholar.work）及中转节点，本项目不对其可用性、稳定性、时效性、准确性做任何承诺，认证协议、接口或校园网策略变更后可能随时失效。
6. **责任限制**：本软件按「现状」提供，不附带任何明示或暗示的担保。因使用或无法使用本软件造成的任何直接或间接损失（包括但不限于网络中断、账号异常、数据丢失、设备问题等），作者不承担任何责任。
7. **版权与致谢**：本项目包含参考开源项目、原桌面端工具与官方使用说明的内容，相关权利归各原作者所有；如涉及侵权，请联系删除。

**使用本项目即表示您已阅读并同意以上声明；否则请勿下载、安装或使用。**

## 赞赏

如果这个工具帮到了你，欢迎请作者喝杯奶茶

<p align="center">
  <img src="赞赏码.jpg" width="300" alt="赞赏码">
</p>

## 许可

[MIT](LICENSE)
