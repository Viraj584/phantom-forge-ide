import { useEffect, useRef } from "react";
import { Terminal } from "@xterm/xterm";
import { FitAddon } from "@xterm/addon-fit";
import "@xterm/xterm/css/xterm.css";
import {
  PTY_PATH,
  type PtyServer,
  type PtyClient,
} from "../../shared/api-types";
export default function Shell() {
  const host = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const terminal = new Terminal({
      fontSize: 13,
      theme: { background: "#08080a" },
    });
    const fit = new FitAddon();
    terminal.loadAddon(fit);
    terminal.open(host.current!);
    terminal.focus();
    let socket: WebSocket,
      ready = false,
      stop = false,
      retry = 0,
      timer: number;
    function send(frame: PtyClient) {
      if (ready && socket.readyState === 1) socket.send(JSON.stringify(frame));
    }
    function resize() {
      const size = fit.proposeDimensions();
      if (!size || !host.current?.offsetWidth) return;
      const cols = Math.min(500, size.cols),
        rows = Math.min(500, size.rows);
      terminal.resize(cols, rows);
      send({ type: "resize", cols, rows });
    }
    const observer = new ResizeObserver(resize);
    observer.observe(host.current!);
    terminal.onData((data) => {
      if (JSON.stringify(data).length < 16000) send({ type: "input", data });
      else terminal.writeln("Paste too large");
    });
    function connect() {
      socket = new WebSocket(
        (location.protocol === "https:" ? "wss://" : "ws://") +
          location.host +
          PTY_PATH,
      );
      socket.onmessage = (event) => {
        const msg: PtyServer = JSON.parse(event.data);
        switch (msg.type) {
          case "ready":
            ready = true;
            retry = 0;
            resize();
            break;
          case "output":
            terminal.write(msg.data);
            break;
          case "error":
            terminal.writeln(msg.message);
            break;
          case "exit":
            stop = true;
            terminal.writeln("Shell exited " + (msg.exit_code ?? ""));
            break;
        }
      };
      socket.onclose = (event) => {
        ready = false;
        if (stop) return;
        if (event.code === 1008) {
          terminal.writeln("Shell access denied");
          return;
        }
        terminal.writeln("\r\nDisconnected. Starting a new shell…");
        timer = window.setTimeout(
          connect,
          Math.min(10000, 500 * 2 ** retry++ * (1 + Math.random())),
        );
      };
    }
    connect();
    return () => {
      stop = true;
      clearTimeout(timer);
      observer.disconnect();
      send({ type: "close" });
      socket.close();
      terminal.dispose();
    };
  }, []);
  return <div className="grow shell" ref={host} />;
}
