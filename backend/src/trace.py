# Executed inside the isolated GDB interpreter.
import gdb
import json

def emit(**record):
    print("@@" + json.dumps(record), flush=True)

events = []
gdb.events.stop.connect(events.append)
gdb.events.exited.connect(events.append)
gdb.execute("set disassembly-flavor intel")
gdb.execute("set debuginfod enabled off")
gdb.execute("break " + entry)
gdb.execute("run < input > /dev/null 2>&1")
for step in range(steps + 1):
    event = events[-1]
    if isinstance(event, gdb.ExitedEvent):
        emit(stop="exited", code=getattr(event, "exit_code", None))
        break
    if isinstance(event, gdb.SignalEvent):
        emit(stop="signal")
        break
    frame = gdb.newest_frame()
    regs = {}
    for name in "rax rbx rcx rdx rsi rdi rbp rsp r8 r9 r10 r11 r12 r13 r14 r15 rip eflags".split():
        try:
            regs[name] = hex(int(frame.read_register(name)) & ((1 << 64) - 1))
        except gdb.error:
            regs[name] = None
    words = []
    for i in range(16):
        addr = int(regs["rsp"], 16) + i * 8
        try:
            value = hex(int.from_bytes(gdb.selected_inferior().read_memory(addr, 8), "little"))
        except gdb.MemoryError:
            value = None
        words.append(dict(address=hex(addr), value=value))
    emit(step=step, line=frame.find_sal().line or None, registers=regs, stack=words,
         instruction=frame.architecture().disassemble(frame.pc(), count=1)[0]["asm"])
    if step < steps:
        gdb.execute("stepi")

