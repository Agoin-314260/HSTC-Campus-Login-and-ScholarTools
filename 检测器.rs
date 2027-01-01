// 校园网轻量检测器（定时任务专用，纯 Rust 标准库、无第三方依赖、GUI 子系统不弹控制台）
//
// 每 10 分钟由「校园网自动检测」任务计划启动：
//   1. 依次用明文 HTTP 探测（不跟随跳转，1.5 秒超时，某个地址失败自动换下一个）：
//      doh.scholar.work → connect.rom.miui.com/generate_204 → www.msftconnecttest.com → captive.apple.com
//   2. 任一地址返回 2xx/4xx/5xx 等正常响应 → 判定在线，直接退出（不启动主程序、零窗口、占用极低）
//   3. 返回 3xx 跳转（被网关劫持到认证页）→ 判定掉线，隐藏启动主程序 --silent --periodic 重新认证
//   4. 全部探测失败时，再检测校内网关 rz.hstc.edu.cn:80 是否可达：
//        可达（在校园网但认证掉了）→ 启动主程序重新认证；
//        不可达（没联网/WiFi 断开）→ 什么都不做，避免无谓占用。
// 主程序路径由任务计划参数传入（"%LOCALAPPDATA%\校园网登录器\校园网检测器.exe" "<主程序 exe 路径>"）。
#![windows_subsystem = "windows"]

use std::io::{Read, Write};
use std::net::{SocketAddr, TcpStream, ToSocketAddrs};
use std::os::windows::process::CommandExt;
use std::process::Command;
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
            let mut 缓冲 = [0u8; 512];
            let mut 已读 = 0usize;
            loop {
                match 流.read(&mut 缓冲[已读..]) {
                    Ok(0) => break,
                    Ok(n) => {
                        已读 += n;
                        if 已读 >= 缓冲.len() || 缓冲[..已读].windows(4).any(|w| w == b"\r\n\r\n") {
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
    let 超时 = Duration::from_millis(1200);
    if let Ok(地址列表) = ("rz.hstc.edu.cn", 80).to_socket_addrs() {
        for 地址 in 地址列表 {
            if TcpStream::connect_timeout(&地址, 超时).is_ok() {
                return true;
            }
        }
    }
    false
}

fn 启动主程序(主程序: &str) {
    let _ = Command::new(主程序)
        .arg("--silent")
        .arg("--periodic")
        .creation_flags(0x0800_0000) // CREATE_NO_WINDOW：不弹控制台
        .spawn();
}

fn main() {
    let 参数: Vec<String> = std::env::args().collect();
    if 参数.len() < 2 {
        return;
    }
    let 主程序 = &参数[1];
    for (主机, 路径) in 探测列表.iter() {
        if let Some(码) = 探测(主机, 路径) {
            if (300..400).contains(&码) {
                // 被网关 302 劫持到认证页：掉线，后台重新认证
                启动主程序(主程序);
            }
            // 2xx/4xx/5xx 等其他非跳转响应：在线，直接退出
            return;
        }
    }
    if 校内网关可达() {
        // 在校园网内但外部探测全失败：大概率认证掉线，交给主程序处理
        启动主程序(主程序);
    }
    // 全部探测失败且校内网关也不可达：没联网/WiFi 断开，静默退出
}
