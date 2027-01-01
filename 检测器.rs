// 校园网轻量检测器（事件触发 + 每 10 分钟定时检测共用；纯 Rust 标准库、无第三方依赖、GUI 子系统无控制台）
//
// 用法：校园网检测器.exe "<主程序 exe 路径>" [event|periodic]
//
// 流程：
//   1. 4 个明文 HTTP 探测地址并行请求（connect.rom.miui.com/generate_204、msftconnecttest、captive.apple.com、
//      doh.scholar.work；1.2 秒超时，不跟随跳转，任一失败自动换下一个，取最快响应）
//   2. 收到 2xx/4xx/5xx 等正常响应 → 在线，直接退出（不启动主程序、零窗口、毫秒级完成）
//   3. 收到 3xx 跳转（被网关劫持到认证页）→ 掉线，隐藏启动主程序重新认证：
//        periodic 模式 → 主程序 --silent --periodic（立即认证、退出码恒 0）
//        event 模式    → 主程序 --silent（刚开机/唤醒时最多等 30 秒网络就绪）
//   4. 全部探测失败时，再检测校内网关 rz.hstc.edu.cn:80 是否可达：
//        可达（在校园网但认证掉了）→ 启动主程序；
//        不可达（没联网/WiFi 断开）→ 定时模式直接退出；事件模式最多再等 6 秒重试（等网络就绪），仍不可达才退出。
// 整个在线检测只启动一个约 200KB 的原生进程、几毫秒 CPU，不加载 Python/不启动主程序。
#![windows_subsystem = "windows"]

use std::io::{Read, Write};
use std::net::{SocketAddr, TcpStream, ToSocketAddrs};
use std::os::windows::process::CommandExt;
use std::process::Command;
use std::sync::mpsc;
use std::thread;
use std::time::Duration;

const 探测列表: [(&str, &str); 4] = [
    ("connect.rom.miui.com", "/generate_204"),
    ("www.msftconnecttest.com", "/connecttest.txt"),
    ("captive.apple.com", "/"),
    ("doh.scholar.work", "/"),
];

fn 探测(主机: &str, 路径: &str) -> Option<u16> {
    let 超时 = Duration::from_millis(1200);
    let 地址列表: Vec<SocketAddr> = (主机, 80).to_socket_addrs().ok()?.collect();
    for 地址 in 地址列表 {
        if let Ok(mut 流) = TcpStream::connect_timeout(&地址, 超时) {
            let _ = 流.set_read_timeout(Some(超时));
            let _ = 流.set_write_timeout(Some(超时));
            let 请求 = format!(
                "GET {} HTTP/1.1\r\nHost: {}\r\nUser-Agent: Mozilla/5.0\r\nConnection: close\r\n\r\n",
                路径, 主机
            );
            if 流.write_all(请求.as_bytes()).is_err() {
                continue;
            }
            let mut 缓冲 = [0u8; 256];
            let mut 已读 = 0usize;
            loop {
                match 流.read(&mut 缓冲[已读..]) {
                    Ok(0) => break,
                    Ok(n) => {
                        已读 += n;
                        // 只要状态行完整就立刻解析，不必等响应头全部收完
                        let 文本 = String::from_utf8_lossy(&缓冲[..已读]);
                        if let Some(行) = 文本.lines().next() {
                            if 文本.contains('\n') || 已读 >= 缓冲.len() {
                                let mut 片段 = 行.split_whitespace();
                                if 片段.next().map(|v| v.starts_with("HTTP/")).unwrap_or(false) {
                                    if let Some(码) = 片段.next().and_then(|c| c.parse::<u16>().ok()) {
                                        return Some(码);
                                    }
                                }
                            }
                        }
                        if 已读 >= 缓冲.len() {
                            break;
                        }
                    }
                    Err(_) => break,
                }
            }
            let 文本 = String::from_utf8_lossy(&缓冲[..已读]);
            if let Some(行) = 文本.lines().next() {
                let mut 片段 = 行.split_whitespace();
                if 片段.next().map(|v| v.starts_with("HTTP/")).unwrap_or(false) {
                    if let Some(码) = 片段.next().and_then(|c| c.parse::<u16>().ok()) {
                        return Some(码);
                    }
                }
            }
        }
    }
    None
}

fn 校内网关可达() -> bool {
    let 超时 = Duration::from_millis(1000);
    if let Ok(地址列表) = ("rz.hstc.edu.cn", 80).to_socket_addrs() {
        for 地址 in 地址列表 {
            if TcpStream::connect_timeout(&地址, 超时).is_ok() {
                return true;
            }
        }
    }
    false
}

/// 并行探测：Some(true)=在线，Some(false)=被网关 302 劫持（掉线），None=全部探测失败
fn 检测在线状态() -> Option<bool> {
    let (发送端, 接收端) = mpsc::channel::<Option<u16>>();
    for (主机, 路径) in 探测列表.iter() {
        let 发送 = 发送端.clone();
        thread::spawn(move || {
            let _ = 发送.send(探测(主机, 路径));
        });
    }
    drop(发送端);
    loop {
        match 接收端.recv() {
            Ok(Some(码)) => return Some(!(300..400).contains(&码)),
            Ok(None) => continue,
            Err(_) => return None,
        }
    }
}

fn 启动主程序(主程序: &str, 周期模式: bool) {
    let mut 命令 = Command::new(主程序);
    命令.arg("--silent");
    if 周期模式 {
        命令.arg("--periodic");
    }
    let _ = 命令
        .creation_flags(0x0800_0000) // CREATE_NO_WINDOW：不弹控制台
        .spawn();
}

fn 判定并处理(主程序: &str, 周期模式: bool) -> bool {
    // 返回 true 表示已处理完毕（在线/已启动主程序），false 表示没网络
    match 检测在线状态() {
        Some(true) => true,
        Some(false) => {
            启动主程序(主程序, 周期模式);
            true
        }
        None => {
            if 校内网关可达() {
                启动主程序(主程序, 周期模式);
                true
            } else {
                false
            }
        }
    }
}

fn main() {
    let 参数: Vec<String> = std::env::args().collect();
    if 参数.len() < 2 {
        return;
    }
    let 主程序 = &参数[1];
    let 周期模式 = 参数.get(2).map(|v| v != "event").unwrap_or(true);
    if 判定并处理(主程序, 周期模式) {
        return;
    }
    if !周期模式 {
        // 事件触发（登录/联网/唤醒）时网络可能刚就绪：最多再等 6 秒重试
        for _ in 0..3 {
            thread::sleep(Duration::from_millis(2000));
            if 判定并处理(主程序, 周期模式) {
                return;
            }
        }
    }
}
