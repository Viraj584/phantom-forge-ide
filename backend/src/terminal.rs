use super::*;
use axum::extract::ws::{CloseFrame, Message, WebSocket, WebSocketUpgrade};
use std::{
    os::unix::io::{AsRawFd, FromRawFd},
    process::Stdio,
};
use tokio::io::{AsyncReadExt, AsyncWriteExt};
pub async fn ws(State(a): State<Shared>, upgrade: WebSocketUpgrade) -> Response {
    upgrade
        .max_frame_size(65536)
        .max_message_size(65536)
        .on_upgrade(move |mut socket| async move {
            let code = match session(&mut socket, &a).await {
                Ok(code) => code,
                Err(_) => {
                    let _ = socket
                        .send(Message::Text(
                            json!({"type":"error","message":"Terminal unavailable"})
                                .to_string()
                                .into(),
                        ))
                        .await;
                    1011
                }
            };
            let _ = socket
                .send(Message::Close(Some(CloseFrame {
                    code,
                    reason: "".into(),
                })))
                .await;
        })
}
struct Group(i32);
impl Drop for Group {
    fn drop(&mut self) {
        unsafe {
            libc::kill(-self.0, libc::SIGKILL);
        }
    }
}
async fn session(socket: &mut WebSocket, a: &App) -> io::Result<u16> {
    let mut m = -1;
    let mut s = -1;
    let mut size = libc::winsize {
        ws_row: 24,
        ws_col: 80,
        ws_xpixel: 0,
        ws_ypixel: 0,
    };
    let (master, slave) = unsafe {
        if libc::openpty(
            &mut m,
            &mut s,
            std::ptr::null_mut(),
            std::ptr::null(),
            &size,
        ) != 0
        {
            return Err(io::Error::last_os_error());
        }
        libc::fcntl(m, libc::F_SETFD, libc::FD_CLOEXEC);
        libc::fcntl(s, libc::F_SETFD, libc::FD_CLOEXEC);
        (fs::File::from_raw_fd(m), fs::File::from_raw_fd(s))
    };
    let mut cmd = tokio::process::Command::new("/bin/bash");
    cmd.arg("-i")
        .env_remove("PHANTOM_SESSION_TOKEN")
        .env("TERM", "xterm-256color")
        .current_dir(files::anchor(&a.root))
        .kill_on_drop(true)
        .stdin(Stdio::from(slave.try_clone()?))
        .stdout(Stdio::from(slave.try_clone()?))
        .stderr(Stdio::from(slave));
    unsafe {
        cmd.pre_exec(|| {
            if libc::setsid() < 0 || libc::ioctl(0, libc::TIOCSCTTY, 0) < 0 {
                return Err(io::Error::last_os_error());
            }
            Ok(())
        });
    }
    let mut child = cmd.spawn()?;
    drop(cmd);
    let _guard = Group(child.id().unwrap() as i32);
    let mut writer = tokio::fs::File::from_std(master.try_clone()?);
    let mut reader = tokio::fs::File::from_std(master);
    let mut buf = [0; 8192];
    let mut pending = Vec::new();
    let mut tick = tokio::time::interval(Duration::from_secs(20));
    tick.tick().await;
    let mut pong = Instant::now();
    let mut rate = (Instant::now(), 0);
    if socket
        .send(Message::Text(r#"{"type":"ready"}"#.into()))
        .await
        .is_err()
    {
        return Ok(1000);
    }
    loop {
        let msg = tokio::select! {
        n=reader.read(&mut buf)=>{
        let n=n.unwrap_or(0);if n==0{break}
        pending.extend_from_slice(&buf[..n]);
        let end=match std::str::from_utf8(&pending){Err(e) if e.error_len().is_none()=>e.valid_up_to(),_=>pending.len()};
        let data=String::from_utf8_lossy(&pending[..end]).into_owned();pending.drain(..end);
        Message::Text(json!({"type":"output","data":data}).to_string().into())
        },
        _=tick.tick()=>{if pong.elapsed().as_secs()>=40{break}Message::Ping(Default::default())},
        frame=socket.recv()=>{match frame{
        Some(Ok(Message::Text(t)))=>{
        if rate.0.elapsed().as_secs()>=1{rate=(Instant::now(),0)}rate.1+=1;if rate.1>100{return Ok(1008)}
        let Ok(v)=serde_json::from_str::<V>(&t)else{return Ok(1008)};
        match v["type"].as_str(){
        Some("close")=>break,
        Some("input")=>{let Some(data)=v["data"].as_str()else{return Ok(1008)};writer.write_all(data.as_bytes()).await?;writer.flush().await?;},
        Some("resize")=>{
        let (Some(cols @ 1..=500),Some(rows @ 1..=500))=(v["cols"].as_u64(),v["rows"].as_u64())else{return Ok(1008)};
        size.ws_col=cols as u16;size.ws_row=rows as u16;unsafe{libc::ioctl(writer.as_raw_fd(),libc::TIOCSWINSZ,&size);}
        },_=>return Ok(1008)
        }},
        Some(Ok(Message::Pong(_)))=>pong=Instant::now(),
        Some(Ok(Message::Ping(_)))=>(),
        Some(Ok(Message::Binary(_)))=>return Ok(1008),
        Some(Err(_))=>return Ok(1009),
        _=>break
        }continue}
        };
        if socket.send(msg).await.is_err() {
            break;
        }
    }
    if child.try_wait()?.is_none() {
        let _ = child.start_kill();
    }
    let exit = child.wait().await?.code();
    let _ = socket
        .send(Message::Text(
            json!({"type":"exit","exit_code":exit}).to_string().into(),
        ))
        .await;
    Ok(1000)
}
