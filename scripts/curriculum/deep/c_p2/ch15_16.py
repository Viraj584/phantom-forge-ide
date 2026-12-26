"""Deep C17 Curriculum: Chapter 15 (Processes, Pipes & Signals) and Chapter 16 (Pthreads & Atomics)."""

CH15_STARTER = r"""#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <unistd.h>
#include <sys/wait.h>

int main(void) {
    int p[2], status;
    if (pipe(p)) return 1;
    pid_t pid = fork();
    if (pid < 0) return 1;
    if (!pid) {
        close(p[0]);
        if (dup2(p[1], 1) < 0) _exit(126);
        if (p[1] != 1) close(p[1]);
        char *args[] = {"echo", "ok", NULL};
        char *env[] = {NULL};
        execve("/bin/echo", args, env);
        _exit(127);
    }
    close(p[1]);
    char buf[16];
    ssize_t n;
    while ((n = read(p[0], buf, sizeof buf)) > 0)
        fwrite(buf, 1, (size_t)n, stdout);
    close(p[0]);
    if (waitpid(pid, &status, 0) < 0 || n < 0) return 1;
    if (!WIFEXITED(status) || WEXITSTATUS(status)) return 1;
    return 0;
}
"""

CH15_BROKEN = CH15_STARTER.replace('"echo", "ok"', '"echo", "no"')

CH15_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Imagine running a restaurant kitchen and needing to run a completely separate helper program (say, `/bin/echo` or `gzip`) while capturing everything it produces:
1. **`fork()` — Cloning the Chef**: You press a magic button and the OS instantly clones your entire kitchen into two identical kitchens: the **parent** (the original) and the **child** (the clone). Both resume on the very next line of code! How do they tell who is who? `fork()` returns **`0`** inside the child, and returns the **child's PID** (Process ID, a positive integer) inside the parent (or `-1` if cloning failed).
2. **`pipe(p)` — A One-Way Conveyor Belt Between Kitchens**: Before cloning, you install a one-way conveyor belt (`p[1]` is the **write end** where food goes on, `p[0]` is the **read end** where food comes off). Because the child inherits copies of *both* doors to that belt, each kitchen MUST close the door it does not use! Why? Because the reader waits for **EOF** ("belt closed") until **every single write door in every process** is shut!
3. **`dup2(p[1], STDOUT_FILENO)` + `execve()` — Swapping the Recipe Book**: Inside the child kitchen, `dup2` rewires standard output (fd `1`) straight onto the conveyor belt's write end, and then `execve` replaces the child's entire program image with `/bin/echo` while keeping the same PID and the same redirected file descriptors! That is literally how `bash` executes `ls | grep foo`!
4. **`waitpid()` — Clearing the Finished Ticket**: When a child exits, Linux keeps a tiny kernel entry (a **zombie process**) holding its exit status until the parent collects (**reaps**) it with `waitpid()` and inspects `WIFEXITED(status)` + `WEXITSTATUS(status)`.
5. **Signals (`sigaction`) — A Doorbell Interrupting You Mid-Sentence**: A signal (like `SIGINT` when you press Ctrl+C, or `SIGUSR1`) pauses your normal code at an arbitrary instruction — possibly *right inside* `malloc()` or `printf()`! So a signal handler should do **almost nothing**: just flip a tiny `volatile sig_atomic_t` flag and return, letting your main loop react safely!

Let's unpack two critical details every beginner misses:
- **Copy-on-Write (CoW)**: `fork()` does not actually copy gigabytes of RAM upfront — Linux marks pages shared read-only and copies a page only when parent or child writes to it.
- **`_exit()` vs `exit()` in a child**: Because `fork()` clones unflushed `stdio` buffers too, if `execve()` fails (or a child exits without `exec`), call `_exit(code)` (which exits directly in the kernel) instead of `exit(code)` (which would flush inherited `stdout` buffers a second time and duplicate output!). Better yet, `fflush(stdout)` right *before* `fork()` too.

---

### 2. Under the Hood: Kernel, Bits, Cache & Memory Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** A pipe conveyor belt only stops and says "all done (EOF)" when **every single write door** to that belt is shut—right after `fork()`, both parent and child hold a write door (`write_refs = 2`), so if the parent forgets to close its own write door, it waits forever for *itself* to send food! Meanwhile, the child points its `stdout` door onto the belt with `dup2`, swaps its brain with `execve`, and the parent empties the belt BEFORE picking up the child's exit ticket (`waitpid`).
>
> - **Counting how many open doors still feed the conveyor belt** → **`kernel pipe reference counts` (`read_refs` / `write_refs`)**: `read(p[0])` returns `0` (EOF) only when `write_refs` hits `0`, requiring the parent to call `close(p[1])` immediately after `fork()`.
> - **Rewiring `stdout` onto the pipe and swapping the program** → **`dup2(p[1], 1)` + `execve()` / `_exit()`**: Redirects fd `1` into the pipe before replacing the child image, using `_exit(127)` on failure so inherited `stdio` buffers aren't double-flushed.
> - **Emptying the 64 KB belt before collecting the exit ticket** → **`drain-before-waitpid` & zombie reaping**: Draining `p[0]` before `waitpid(pid, &status, 0)` avoids a full-pipe deadlock and clears the child's kernel zombie entry cleanly.

Watch what happens to the **file descriptor reference counts** on the kernel pipe buffer BEFORE and AFTER closing unused pipe ends:

```text
STEP 1: Parent calls pipe(p) then fork()
  Parent FD table              Kernel Pipe Buffer              Child FD table
  +---------------+          +--------------------+          +---------------+
  | p[0] (read) --+--------->| [ read_refs  = 2 ] |<---------+-- p[0] (read) |
  | p[1] (write) -+--------->| [ write_refs = 2 ] |<---------+-- p[1] (write)|
  +---------------+          +--------------------+          +---------------+

STEP 2: Both close unused ends, Child calls dup2(p[1], 1) + close(p[1]) + execve("/bin/echo")
  Parent FD table              Kernel Pipe Buffer              Child (/bin/echo)
  +---------------+          +--------------------+          +---------------+
  | p[0] (read) --+--------->| [ read_refs  = 1 ] |          | (p[0] closed) |
  | (p[1] closed) |          | [ write_refs = 1 ] |<---------+-- fd 1 (stdout)
  +---------------+          +--------------------+          +---------------+

STEP 3: /bin/echo writes "ok\n" to fd 1 and exits -> kernel closes child's fd 1
                             | [ write_refs = 0 ] |  <-- NOW Parent's read(p[0]) returns 0 (EOF)!
```

Look how crystal-clear that makes the classic pipe-hang bug: if the parent forgot `close(p[1])`, `write_refs` would drop from `2` to `1` when the child exited — NEVER reaching `0` — and the parent would hang forever inside `read(p[0], ...)` waiting for itself to write!

#### Line-by-Line Hand-Trace Table (Pipeline Launcher)

| Step | Process | Line | Kernel / FD / Buffer State | Why |
| --- | --- | --- | --- | --- |
| 1 | Parent | `pipe(p)` | Allocates 64 KB kernel ring buffer; `p[0]=3` (read), `p[1]=4` (write). | Must be created BEFORE `fork()` so both processes share the same kernel pipe object. |
| 2 | Parent | `pid = fork()` | Clones process; parent gets `pid > 0`, child gets `pid == 0`. | Both inherit fds `3` and `4` referencing the same pipe. |
| 3 | Child | `close(p[0]); dup2(p[1], 1);` | Child drops read end; fd `1` now points to pipe write end. | Whatever the new program writes to `stdout` flows straight into the pipe! |
| 4 | Child | `execve("/bin/echo", args, env);` | Replaces child memory with `/bin/echo`; if it fails, `_exit(127)`. | Success never returns; `_exit` avoids flushing inherited parent `stdio` buffers on error. |
| 5 | Parent | `close(p[1]);` | Drops parent's write ref (`write_refs` becomes `1`). | Mandatory! Otherwise parent's `read` can never observe EOF. |
| 6 | Parent | `while ((n = read(p[0], ...)) > 0)` | Reads `"ok\n"`, forwards to `stdout`, then observes `n == 0` (EOF). | Drains pipe BEFORE `waitpid` so child cannot block on a full 64 KB pipe buffer! |
| 7 | Parent | `waitpid(pid, &status, 0)` | Reaps child zombie; `WIFEXITED(status) == 1`, `WEXITSTATUS(status) == 0`. | Guarantees child finished cleanly and frees its PID slot in the kernel process table. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough A — Foundation: `fork()`, `_exit()`, and Reaping with `waitpid()`

Notice `fflush(stdout)` right before `fork()` so any buffered text is written once by the parent instead of being cloned into the child and printed twice!

```c
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <unistd.h>
#include <sys/wait.h>
#include <errno.h>

int main(void) {
    printf("launching child\n");
    fflush(stdout); /* Always flush stdio buffers BEFORE fork()! */

    pid_t pid = fork();
    if (pid < 0) return 1;
    if (pid == 0) {
        /* Child does work and exits directly via _exit() */
        _exit(7);
    }

    int status = 0;
    pid_t done;
    do {
        done = waitpid(pid, &status, 0);
    } while (done < 0 && errno == EINTR);

    if (done < 0) return 1;
    if (WIFEXITED(status)) {
        printf("child exited cleanly with code %d\n", WEXITSTATUS(status));
        return WEXITSTATUS(status) == 7 ? 0 : 1;
    }
    return 1;
}
```

#### Walkthrough B — Subtle Twist: Async-Signal-Safe Flag Handoff with `sigaction()`

Why use `sigaction()` instead of the ancient `signal()` function? Because `signal()` behavior varies across Unix systems (some reset the handler after one delivery!), whereas `sigaction()` gives you explicit control over `sa_mask` and `sa_flags`. Inside the handler, we **only** write to `volatile sig_atomic_t` — never calling `printf`, `malloc`, or `free`!

```c
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <signal.h>

static volatile sig_atomic_t got_usr1 = 0;

static void on_usr1(int sig) {
    (void)sig;
    got_usr1 = 1; /* Async-signal-safe: single atomic flag write */
}

int main(void) {
    struct sigaction sa = {0};
    sa.sa_handler = on_usr1;
    sigemptyset(&sa.sa_mask);
    sa.sa_flags = 0;

    if (sigaction(SIGUSR1, &sa, NULL) != 0) return 1;

    /* Deterministically deliver SIGUSR1 to ourselves */
    if (raise(SIGUSR1) != 0) return 1;

    /* All real I/O happens back in normal main control flow */
    if (got_usr1)
        printf("handled SIGUSR1 safely (flag=%d)\n", (int)got_usr1);
    else
        return 1;
    return 0;
}
```

#### Walkthrough C — Production: Pipe Worker with `EINTR` Retry & Exit Verification

Here a parent forks a dedicated worker process connected by a pipe, streams a message back, drains the pipe completely even if interrupted by `EINTR`, closes the read end, and verifies the worker's exact exit code.

```c
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <unistd.h>
#include <sys/wait.h>
#include <errno.h>
#include <string.h>

static int write_all_raw(int fd, const char *p, size_t n) {
    while (n > 0) {
        ssize_t w = write(fd, p, n);
        if (w < 0 && errno == EINTR) continue;
        if (w <= 0) return -1;
        p += w;
        n -= (size_t)w;
    }
    return 0;
}

int main(void) {
    int p[2];
    if (pipe(p) != 0) return 1;

    fflush(stdout);
    pid_t pid = fork();
    if (pid < 0) { close(p[0]); close(p[1]); return 1; }

    if (pid == 0) {
        close(p[0]); /* Child only writes */
        const char msg[] = "worker-ready";
        int err = write_all_raw(p[1], msg, sizeof msg - 1);
        close(p[1]);
        _exit(err == 0 ? 0 : 2);
    }

    close(p[1]); /* Parent only reads */
    char buf[32] = {0};
    size_t got = 0;
    for (;;) {
        ssize_t r = read(p[0], buf + got, (sizeof buf - 1) - got);
        if (r < 0 && errno == EINTR) continue;
        if (r < 0) { close(p[0]); return 1; }
        if (r == 0) break;
        got += (size_t)r;
        if (got == sizeof buf - 1) break;
    }
    close(p[0]);

    int status = 0;
    while (waitpid(pid, &status, 0) < 0) {
        if (errno != EINTR) return 1;
    }
    if (!WIFEXITED(status) || WEXITSTATUS(status) != 0) return 1;

    printf("received (%zu): %s\n", got, buf);
    return 0;
}
```

---

### 4. Side-by-Side Comparisons & Famous Traps

| Mechanism | Purpose | Key Contract / Pitfall |
| --- | --- | --- |
| **`fork()`** | Clone current process | Returns `0` in child, child PID in parent, `-1` on error; flush `stdio` first! |
| **`execve(path, argv, envp)`** | Replace process image in place | Never returns on success; call `_exit(127)` if it returns (failure). |
| **`_exit(code)` vs `exit(code)`** | Terminate process | Child after `fork` (before `exec`) must use `_exit` to avoid double-flushing parent streams. |
| **`pipe(p)` + `dup2(old, new)`** | Connect processes via kernel FIFO | Close ALL unused ends in BOTH processes; drain before `waitpid` to avoid pipe-full deadlock! |
| **`waitpid(pid, &st, 0)`** | Collect finished child | Check `WIFEXITED(st)` before `WEXITSTATUS(st)` (or `WIFSIGNALED` / `WTERMSIG`). |
| **`sigaction()` + `volatile sig_atomic_t`** | Asynchronous signal notification | Only async-signal-safe operations inside handler; never `printf`, `malloc`, or `pthread_mutex_lock`. |

> **Famous Trap + Official Fix**
>
> **Trap 1 — Deadlocking on a Pipe (Two Classic Ways!):**
> ```text
> /* DEADLOCK A: Parent forgot close(p[1]) -> read(p[0]) blocks forever after child exits! */
> /* DEADLOCK B: Parent calls waitpid(pid) BEFORE draining p[0] ->
>    if child writes > 64 KB, child blocks waiting for parent to read,
>    while parent blocks in waitpid waiting for child to exit! */
> ```
> **Trap 2 — Calling `printf()` or `malloc()` Inside a Signal Handler:**
> Both `printf` and `malloc` hold internal mutex locks in glibc. If `SIGINT` interrupts your program while `main` holds that lock, calling `printf`/`malloc` inside the signal handler tries to acquire the exact same lock and **deadlocks your process forever** (or corrupts heap metadata!).
>
> **Official Fix:** Close unused pipe ends immediately after `fork()` in BOTH parent and child; drain the pipe fully BEFORE calling `waitpid()`; and keep signal handlers strictly limited to setting a `volatile sig_atomic_t` flag (or writing 1 byte to a nonblocking self-pipe).

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** With two conveyor belts running between parent and child, each kitchen shuts the two doors it doesn't use right after cloning—and once the parent finishes putting `"hello"` on the outbound belt, it MUST slam that write door shut so the child knows the message is over and can finish!
>
> - **Simple Rule** → **Engineering Invariant**: Enforce disjoint pipe ownership immediately after `fork()` (Parent keeps `{to_child[1], from_child[0]}`, Child keeps `{to_child[0], from_child[1]}`), close `to_child[1]` to deliver EOF before reading `from_child[0]`, and reap via `waitpid` with `EINTR` retry.
> - **What Breaks First** → **Real Failure Mode**: Leaving `to_child[1]` open in the parent causes a permanent two-pipe deadlock (child blocks waiting for EOF on `to_child[0]` while parent blocks waiting for data on `from_child[0]`).

**Systems Problem:** Build a **two-way parent ↔ child coprocess** using TWO pipes (`to_child` and `from_child`). The parent sends `"hello"`, closes `to_child[1]` to signal end-of-request, the child reads bytes from `to_child[0]`, uppercases ASCII letters `'a'..'z'`, writes `"HELLO"` to `from_child[1]`, and exits `0`. The parent drains `from_child[0]`, reaps the child, and prints the result.

**1. Contract (Inputs, Outputs & Systems Invariant)**
- Every pipe end not owned by a process is closed immediately after `fork()`.
- Four pipe fds total: Parent keeps ONLY `{to_child[1], from_child[0]}`; Child keeps ONLY `{to_child[0], from_child[1]}`.
- Zero zombies left behind; zero leaked fds; handles `EINTR` cleanly.

**2. Edge-Case Interrogation**
- *What if the second `pipe(from_child)` fails?* Must close `to_child[0]` and `to_child[1]` before returning!
- *What if parent does not close `to_child[1]` before reading `from_child[0]`?* Child sits waiting for more input on `to_child[0]` forever while parent waits on `from_child[0]` — classic two-pipe deadlock!
- *What if `read` delivers bytes in 1-byte chunks?* Both child and parent use streaming loops until EOF (`0`).

**3. Plain-English Plan & Hand-Trace**

| Step | Process | Action | Open Pipe FDs Remaining |
| --- | --- | --- | --- |
| 1 | Parent | Create `to_child[2]` and `from_child[2]`, then `fork()`. | Both have 4 fds briefly. |
| 2 | Child | `close(to_child[1])`, `close(from_child[0])`. | Child owns ONLY `to_child[0]` (in) and `from_child[1]` (out). |
| 3 | Parent | `close(to_child[0])`, `close(from_child[1])`. | Parent owns ONLY `to_child[1]` (out) and `from_child[0]` (in). |
| 4 | Parent | Write `"hello"` to `to_child[1]`, then `close(to_child[1])`. | Child receives `"hello"` + EOF! |
| 5 | Child | Uppercases `"hello"` → `"HELLO"`, writes to `from_child[1]`, closes both, `_exit(0)`. | Parent receives `"HELLO"` + EOF! |
| 6 | Parent | Drains `from_child[0]`, closes it, `waitpid()` confirms exit `0`. | Clean completion! |

**4. Annotated Clean Runnable C17 Code**

```c
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <unistd.h>
#include <sys/wait.h>
#include <errno.h>

static int send_bytes(int fd, const char *p, size_t n) {
    while (n > 0) {
        ssize_t w = write(fd, p, n);
        if (w < 0 && errno == EINTR) continue;
        if (w <= 0) return -1;
        p += w;
        n -= (size_t)w;
    }
    return 0;
}

int main(void) {
    int to_child[2], from_child[2];
    if (pipe(to_child) != 0) return 1;
    if (pipe(from_child) != 0) {
        close(to_child[0]); close(to_child[1]);
        return 1;
    }

    fflush(stdout);
    pid_t pid = fork();
    if (pid < 0) return 1;

    if (pid == 0) {
        close(to_child[1]);
        close(from_child[0]);
        char buf[32];
        for (;;) {
            ssize_t r = read(to_child[0], buf, sizeof buf);
            if (r < 0 && errno == EINTR) continue;
            if (r < 0) _exit(2);
            if (r == 0) break;
            for (ssize_t i = 0; i < r; ++i)
                if (buf[i] >= 'a' && buf[i] <= 'z') buf[i] = (char)(buf[i] - 'a' + 'A');
            if (send_bytes(from_child[1], buf, (size_t)r) != 0) _exit(3);
        }
        close(to_child[0]);
        close(from_child[1]);
        _exit(0);
    }

    close(to_child[0]);
    close(from_child[1]);

    const char req[] = "hello";
    if (send_bytes(to_child[1], req, sizeof req - 1) != 0) return 1;
    close(to_child[1]); /* Crucial: delivers EOF to child! */

    char reply[32] = {0};
    size_t got = 0;
    for (;;) {
        ssize_t r = read(from_child[0], reply + got, (sizeof reply - 1) - got);
        if (r < 0 && errno == EINTR) continue;
        if (r < 0) return 1;
        if (r == 0) break;
        got += (size_t)r;
    }
    close(from_child[0]);

    int status = 0;
    while (waitpid(pid, &status, 0) < 0) {
        if (errno != EINTR) return 1;
    }
    if (!WIFEXITED(status) || WEXITSTATUS(status) != 0) return 1;

    printf("coprocess reply: %s\n", reply);
    return 0;
}
```

**5. Scientific Debugging Habit**
When a multiprocess program hangs, open a second terminal and run `ps -ef` (look for `<defunct>` zombie children that weren't reaped!) and `ls -l /proc/<PID>/fd` (instantly shows which process is STILL holding a stray pipe write end open!). Never guess which process is stuck — `strace -f ./your_prog` traces both parent AND child simultaneously!

---

### 6. Build-It-Yourself Mini-Project Lab

Your starter implements a miniature Unix shell command capture: it opens a pipe, forks a child, redirects child `stdout` (`fd 1`) into `p[1]` with `dup2`, executes `/bin/echo ok` via `execve`, drains `p[0]` in the parent, and reaps the child with `waitpid`.

- **Level 1 (Core):** Retry `EINTR` on both `read()` and `waitpid()`, and check `WIFSIGNALED(status)` as well as `WIFEXITED(status)` so a child killed by a signal prints its signal number (`WTERMSIG(status)`).
- **Level 2 (Edge-Case Armor):** Capture the child's `stderr` (`fd 2`) into a *second* pipe (or redirect both `1` and `2` cleanly), test what happens when `execve` is given a nonexistent path (`/bin/no_such_cmd`), and verify the parent catches exit code `127` cleanly!
- **Level 3 (Senior Engineer Upgrade):** Build a two-stage shell pipeline (`cmd1 | cmd2`) by spawning TWO children connected by one shared pipe (`child1` writes stdout to `p[1]`, `child2` reads stdin from `p[0]`), closing both pipe ends in the parent BEFORE waiting on both PIDs!

**Repair exercise**

The broken starter below passes `"no"` as `argv[1]` to `/bin/echo` instead of `"ok"`.

```text
char *args[] = {"echo", "no", NULL};
```

Update `args` so `/bin/echo` prints `"ok"` through the redirected pipe and the parent forwards it to stdout.

**Target stdout**

```text
ok
```

**Hint:** `argv[0]` is the program name (`"echo"`), `argv[1]` is the printed argument (`"ok"`), and the vector must end with `NULL`.
"""

CH16_STARTER = r"""#include <stdio.h>
#include <stdatomic.h>

static int claim(atomic_uint *p, unsigned limit) {
    unsigned old = atomic_load(p);
    while (old < limit) {
        if (atomic_compare_exchange_weak(p, &old, old + 1))
            return 1;
    }
    return 0;
}

int main(void) {
    atomic_uint used = 2;
    int first = claim(&used, 3);
    int second = claim(&used, 3);
    printf("%d %d %u\n", first, second, atomic_load(&used));
    return 0;
}
"""

CH16_BROKEN = CH16_STARTER.replace("old < limit", "old <= limit")

CH16_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Imagine a small café with **one single-person restroom** and a busy lobby full of threads (people sharing the exact same building — i.e., the exact same process address space!):
1. **Mutex (`pthread_mutex_t`) — The Restroom Key**: Only ONE thread can hold the key at a time. Anyone else wanting to read or modify the shared data must lock the mutex first, wait if someone else holds it, do their work quickly, and unlock it so the next thread can enter. Without the key, two threads editing the same variable simultaneously create a **data race** — which in C17 is **Undefined Behavior** (not merely a "lost count"!).
2. **Condition Variable (`pthread_cond_t`) — The Waiting-Room Buzzer**: Suppose a consumer thread locks the mutex and sees the mailbox is still empty (`ready == 0`). If it sits inside holding the key in a spin loop, the producer can NEVER lock the mutex to deliver mail! Instead, `pthread_cond_wait(&cv, &mu)` **atomically unlocks the mutex and puts the consumer to sleep** until `pthread_cond_signal(&cv)` buzzes it awake — and automatically re-locks the mutex before returning! Because wakeups can be **spurious** (false buzzer!) or another consumer may have grabbed the mail first, you MUST **always** check the predicate in a **`while` loop**, never an `if`!
3. **Atomics & Release-Acquire (`<stdatomic.h>`) — Raising a Flag on a Flagpole**: Sometimes locking a full mutex is overkill for a single counter or one-shot publication. C17 atomics let threads read, write, and perform **Compare-And-Swap (CAS)** (`atomic_compare_exchange_weak`) directly in CPU hardware instructions. A **`memory_order_release` store** acts like saying *"finish packing everything into the box BEFORE hoisting the READY flag!"*, and a matching **`memory_order_acquire` load** observing that flag guarantees *"every write the producer did before the release store is now 100% visible to me!"*

Let's clear up the #1 myth in C concurrency right now:
- **`volatile` is NOT for threads!** `volatile` only tells the compiler not to cache a variable in a register; it emits **no CPU memory fences**, provides **no atomic read-modify-write**, and still causes a C17 **data race (UB)** between threads! Always use `pthread_mutex_t` or `<stdatomic.h>` for inter-thread communication.

---

### 2. Under the Hood: Kernel, Bits, Cache & Memory Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** If the mailbox is empty, the consumer cannot nap while clutching the restroom key (`mu`), so `pthread_cond_wait` hands back the key and falls asleep in ONE indivisible blink—and re-checks the mailbox in a `while` loop upon waking just in case of a false buzzer! For a lock-free counter, two threads race to trade the old ticket number for `old + 1` with CAS: only one wins, and the loser automatically learns the new ticket number to check if the limit is already full.
>
> - **Dropping the key and falling asleep in one unbreakable step** → **`atomic unlock-and-sleep` (`pthread_cond_wait(&cv, &mu)`)**: Eliminates the lost-wakeup race by releasing `mu` and entering the wait queue atomically, then reacquiring `mu` before returning.
> - **Double-checking the mailbox every time the buzzer rings** → **`predicate while-loop` (`while (!ready)`)**: Defends against spurious OS wakeups and stolen items when multiple consumers share a condition variable.
> - **Trading `old` for `old + 1` only if nobody beat you to it** → **`CAS retry loop` (`atomic_compare_exchange_weak`)**: Atomically updates `*p` from `2` to `3` for Thread A, while refreshing Thread B's local `old` to `3` so `while (old < limit)` exits cleanly.

Trace the exact handoff between a Consumer thread and a Producer thread using a mutex + condition variable (notice how `pthread_cond_wait` solves the "lost wakeup" race by unlocking `mu` and entering the wait queue **atomically**):

```text
  CONSUMER THREAD                             PRODUCER THREAD
  ----------------------------------          ----------------------------------
  pthread_mutex_lock(&mu)
  check while (!ready) -> 0 (empty)
  pthread_cond_wait(&cv, &mu):
    [atomically releases mu & sleeps]   --->  pthread_mutex_lock(&mu)
             (sleeping...)                    value = 42;
             (sleeping...)                    ready = 1;
             (sleeping...)                    pthread_cond_signal(&cv);
    [woken; waits to reacquire mu]      <---  pthread_mutex_unlock(&mu);
    [reacquires mu, returns!]
  re-check while (!ready) -> 1 (OK!)
  int result = value;  (sees 42!)
  pthread_mutex_unlock(&mu);
```

Now trace **Compare-And-Swap (CAS)** under contention when two threads simultaneously call `claim(&used, 3)` starting at `used == 2`:

```text
Shared atomic_uint used = 2  (limit = 3)

  Thread A                              Thread B
  old = atomic_load(&used) -> 2         old = atomic_load(&used) -> 2
  old < 3 (true!)                       old < 3 (true!)
  CAS(&used, &old(2), 3):
    used == 2? YES! -> writes 3         CAS(&used, &old(2), 3):
    returns TRUE! (Thread A wins!)        used == 2? NO (it is now 3!)
                                          CAS writes actual (3) INTO old!
                                          returns FALSE!
                                        Loop re-checks while (old < 3):
                                          3 < 3 is FALSE -> returns 0 cleanly!
```

#### Line-by-Line Hand-Trace Table (`claim` CAS Loop)

| Step | Line | `used` (Shared) | Local `old` | Why |
| --- | --- | --- | --- | --- |
| 1 | `unsigned old = atomic_load(p);` | `2` | `2` | Snapshots current value once before entering the retry loop. |
| 2 | `while (old < limit)` | `2` | `2` (`2 < 3` true) | Checks capacity invariant BEFORE attempting reservation. |
| 3 | `atomic_compare_exchange_weak(p, &old, old + 1)` | `2` → `3` | `2` | Atomically swaps `2 -> 3` iff `*p == 2`; returns `1` (first call wins!). |
| 4 | Second call: `old = atomic_load(p)` | `3` | `3` | Reads updated counter `3`. |
| 5 | `while (old < limit)` | `3` | `3` (`3 < 3` false) | Immediately rejects without touching `*p`; returns `0`. |
| 6 | *If contended:* CAS fails when `*p == 3` | `3` | updated `2` → `3` | Failure refreshes `old` with `*p` automatically, so the next loop check sees `3 < 3` (false) and stops! |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough A — Foundation: Mutex + Condition Variable Mailbox

Watch how the shared state (`value`, `ready`) is touched ONLY while holding `mu`, and `pthread_cond_wait` sits inside `while (!ready)`. Even if the producer finishes *before* the consumer ever calls `pthread_cond_wait`, `ready` is already `1`, so the consumer never blocks!

```c
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <pthread.h>

static pthread_mutex_t mu = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t cv = PTHREAD_COND_INITIALIZER;
static int mailbox_val = 0;
static int mailbox_ready = 0;

static void *producer(void *arg) {
    (void)arg;
    pthread_mutex_lock(&mu);
    mailbox_val = 42;
    mailbox_ready = 1;
    pthread_cond_signal(&cv);
    pthread_mutex_unlock(&mu);
    return NULL;
}

int main(void) {
    pthread_t th;
    if (pthread_create(&th, NULL, producer, NULL) != 0) return 1;

    pthread_mutex_lock(&mu);
    while (!mailbox_ready) {
        pthread_cond_wait(&cv, &mu);
    }
    int result = mailbox_val;
    pthread_mutex_unlock(&mu);

    if (pthread_join(th, NULL) != 0) return 1;
    printf("received=%d\n", result);
    return 0;
}
```

#### Walkthrough B — Subtle Twist: Lock-Free Release-Acquire Publication Across Two Threads

Here `payload` is a completely ordinary non-atomic `int`! Why is reading `payload` in the consumer NOT a data race? Because the producer writes `payload = 17` **before** `atomic_store_explicit(&ready, 1, memory_order_release)`, and the consumer reads `payload` **only after** `atomic_load_explicit(&ready, memory_order_acquire)` observes `1`! That release-acquire pair creates a C17 **synchronizes-with / happens-before** edge.

```c
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <pthread.h>
#include <stdatomic.h>
#include <sched.h>

static int payload = 0;
static atomic_int published = 0;

static void *publisher_fn(void *arg) {
    (void)arg;
    payload = 17; /* Ordinary write BEFORE release store */
    atomic_store_explicit(&published, 1, memory_order_release);
    return NULL;
}

int main(void) {
    pthread_t t;
    if (pthread_create(&t, NULL, publisher_fn, NULL) != 0) return 1;

    while (atomic_load_explicit(&published, memory_order_acquire) == 0) {
        sched_yield();
    }
    /* Synchronizes-with guarantees payload == 17 is visible with zero data race! */
    int seen = payload;

    if (pthread_join(t, NULL) != 0) return 1;
    printf("published payload=%d\n", seen);
    return 0;
}
```

#### Walkthrough C — Production: Contended Multi-Thread CAS Quota Reservation

Four worker threads simultaneously try to claim up to 5 slots each from a shared quota capped at `limit = 5`. Watch how the `atomic_compare_exchange_weak` loop guarantees the sum of grants across ALL 4 threads is **always** strictly `5` — never `6`, never `4`, with zero mutexes!

```c
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <pthread.h>
#include <stdatomic.h>

typedef struct {
    atomic_uint *used;
    unsigned limit;
    unsigned won;
} WorkerArg;

static int try_claim(atomic_uint *p, unsigned limit) {
    unsigned old = atomic_load_explicit(p, memory_order_relaxed);
    while (old < limit) {
        if (atomic_compare_exchange_weak_explicit(
                p, &old, old + 1u,
                memory_order_acq_rel, memory_order_relaxed)) {
            return 1;
        }
        /* On failure, 'old' was updated to the latest value of *p! */
    }
    return 0;
}

static void *worker(void *raw) {
    WorkerArg *w = raw;
    for (int i = 0; i < 5; ++i) {
        if (try_claim(w->used, w->limit)) ++w->won;
    }
    return NULL;
}

int main(void) {
    atomic_uint used = 0;
    pthread_t tids[4];
    WorkerArg args[4];

    for (int i = 0; i < 4; ++i) {
        args[i] = (WorkerArg){ .used = &used, .limit = 5u, .won = 0u };
        if (pthread_create(&tids[i], NULL, worker, &args[i]) != 0) return 1;
    }

    unsigned total_won = 0;
    for (int i = 0; i < 4; ++i) {
        if (pthread_join(tids[i], NULL) != 0) return 1;
        total_won += args[i].won;
    }
    printf("total_won=%u final_used=%u\n", total_won, atomic_load(&used));
    return (total_won == 5u && atomic_load(&used) == 5u) ? 0 : 1;
}
```

---

### 4. Side-by-Side Comparisons & Famous Traps

| Primitive | Blocks / Sleeps? | Multi-Variable Invariants? | Memory Ordering | Use When |
| --- | --- | --- | --- | --- |
| **`pthread_mutex_t`** | Yes (OS sleeps waiter) | **Yes** (protects entire structs!) | Acquire on lock, release on unlock | Default choice for shared data structures, queues, maps. |
| **`pthread_cond_t`** | Yes (sleeps until signaled) | Pairs with mutex | Same as mutex | Waiting for a condition to become true without burning 100% CPU spinning. |
| **`_Atomic` (`seq_cst`, default)** | No (lock-free if HW supports) | Single object only | Single global total order | Flags, refcounts, stats, lock-free queues when simplicity beats micro-tuning. |
| **`_Atomic` (`acquire`/`release`)** | No | Publishes prior plain writes | Happens-before between store & load | One-shot publication, ring-buffer head/tail pointers. |
| **`_Atomic` (`relaxed`)** | No | Counter only (no ordering!) | Atomicity only — NO visibility of other writes! | Pure telemetry counters where ordering with other data doesn't matter. |
| **`volatile`** | N/A | **NEVER use for threads!** | **None** (Data race = UB!) | Hardware registers and single-thread `sig_atomic_t` signal flags only. |

> **Famous Trap + Official Fix**
>
> **Trap 1 — `if` Instead of `while` Around `pthread_cond_wait`:**
> ```text
> /* BROKEN — SPURIOUS WAKEUP OR STOLEN ITEM BUG! */
> pthread_mutex_lock(&mu);
> if (queue_len == 0)
>     pthread_cond_wait(&cv, &mu);
> item = queue_pop(); /* CRASH / CORRUPTION if queue_len is still 0! */
> pthread_mutex_unlock(&mu);
> ```
> **Trap 2 — Stale Desired Value Outside a CAS Loop:**
> ```text
> /* BROKEN — INSTALLS STALE VALUE AFTER CONTENTION! */
> unsigned old = atomic_load(p);
> unsigned desired = old + 1;  /* BUG: computed ONCE before loop! */
> while (!atomic_compare_exchange_weak(p, &old, desired)) { /* retries wrong desired! */ }
> ```
> **Official Fix:** Always wrap `pthread_cond_wait` inside `while (!predicate)` so the invariant is re-verified under the lock after every wakeup. Inside any CAS loop, always re-check your limit AND recompute `old + 1` (or `f(old)`) from the freshly updated `old` on every iteration!

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** A 4-slot pass-through window uses ONE lock (`mu`) to guard the tray plus TWO separate buzzers—one to wake a sleeping chef when space opens (`not_full`) and one to wake a sleeping waiter when food arrives (`not_empty`)—so neither ever accidentally wakes the wrong crowd!
>
> - **Simple Rule** → **Engineering Invariant**: Maintain `0 <= q->count <= Q_CAP` exclusively under `q->mu`, wait inside `while (q->count == Q_CAP)` on `not_full` and `while (q->count == 0)` on `not_empty`, and signal the opposite condvar after every state change.
> - **What Breaks First** → **Real Failure Mode**: Replacing `while` with `if` corrupts the ring on spurious wakeups, and sharing a single condvar with `pthread_cond_signal` risks waking another producer when a consumer is needed (deadlock).

**Systems Problem:** Build a thread-safe **bounded producer-consumer queue** (`cap = 4`) where a producer pushes integers `1..8` and a consumer pops all 8 items and sums them (`36`). Because `8 > 4`, the producer MUST sleep cleanly when full and the consumer MUST sleep cleanly when empty — zero busy-waiting, zero data races, zero deadlocks!

**1. Contract (Inputs, Outputs & Systems Invariant)**
- Queue holds `0 <= count <= CAP` items at all times; `head` is next pop index, `tail = (head + count) % CAP` is next push index.
- Every access to `buf`, `head`, `count` happens strictly while holding `mu`.
- Two condition variables: `not_full` (wakes blocked producers when `count` drops below `CAP`) and `not_empty` (wakes blocked consumers when `count` rises above `0`).

**2. Edge-Case Interrogation**
- *Why TWO condition variables instead of one?* With one condvar, a producer calling `signal` could accidentally wake another sleeping producer instead of a consumer — risking deadlock! Separate `not_full` and `not_empty` prevent lost wakeups cleanly.
- *What if a spurious wakeup hits either side?* Both wait loops test `while (q->count == CAP)` and `while (q->count == 0)`.
- *Lock acquisition order?* Only one mutex (`q->mu`) exists here, so AB/BA deadlock is structurally impossible! (Whenever you DO need two mutexes, enforce one strict global locking order!)

**3. Plain-English Plan & Hand-Trace (`CAP = 4`, items `1..8`)**

| Step | Thread | Queue State (`count`) | Action |
| --- | --- | --- | --- |
| 1 | Producer | `0 -> 4` | Pushes `1, 2, 3, 4`, signals `not_empty` each time. |
| 2 | Producer | `4 == CAP` | Enters `pthread_cond_wait(&not_full, &mu)` → releases `mu` & sleeps! |
| 3 | Consumer | `4 -> 3` | Locks `mu`, pops `1`, calls `pthread_cond_signal(&not_full)`, unlocks `mu`. |
| 4 | Producer | `3 < CAP` | Wakes, reacquires `mu`, pushes `5`, continues until `8` pushed. |
| 5 | Consumer | Drains all 8 | Sums `1+2+3+4+5+6+7+8 = 36`, both threads join cleanly! |

**4. Annotated Clean Runnable C17 Code**

```c
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <pthread.h>

enum { Q_CAP = 4 };

typedef struct {
    int buf[Q_CAP];
    size_t head;
    size_t count;
    pthread_mutex_t mu;
    pthread_cond_t not_empty;
    pthread_cond_t not_full;
} BoundedQueue;

static void bq_init(BoundedQueue *q) {
    q->head = 0;
    q->count = 0;
    pthread_mutex_init(&q->mu, NULL);
    pthread_cond_init(&q->not_empty, NULL);
    pthread_cond_init(&q->not_full, NULL);
}

static void bq_destroy(BoundedQueue *q) {
    pthread_cond_destroy(&q->not_full);
    pthread_cond_destroy(&q->not_empty);
    pthread_mutex_destroy(&q->mu);
}

static void bq_push(BoundedQueue *q, int val) {
    pthread_mutex_lock(&q->mu);
    while (q->count == Q_CAP)
        pthread_cond_wait(&q->not_full, &q->mu);
    q->buf[(q->head + q->count) % Q_CAP] = val;
    ++q->count;
    pthread_cond_signal(&q->not_empty);
    pthread_mutex_unlock(&q->mu);
}

static int bq_pop(BoundedQueue *q) {
    pthread_mutex_lock(&q->mu);
    while (q->count == 0)
        pthread_cond_wait(&q->not_empty, &q->mu);
    int val = q->buf[q->head];
    q->head = (q->head + 1u) % Q_CAP;
    --q->count;
    pthread_cond_signal(&q->not_full);
    pthread_mutex_unlock(&q->mu);
    return val;
}

static void *prod_thread(void *raw) {
    BoundedQueue *q = raw;
    for (int i = 1; i <= 8; ++i) bq_push(q, i);
    return NULL;
}

int main(void) {
    BoundedQueue q;
    bq_init(&q);

    pthread_t prod;
    if (pthread_create(&prod, NULL, prod_thread, &q) != 0) return 1;

    int sum = 0;
    for (int i = 0; i < 8; ++i) sum += bq_pop(&q);

    if (pthread_join(prod, NULL) != 0) return 1;
    bq_destroy(&q);

    printf("bounded queue sum=%d\n", sum);
    return sum == 36 ? 0 : 1;
}
```

**5. Scientific Debugging Habit**
Never trust "it passed once on my laptop" for threaded code! Compile with **ThreadSanitizer**: `gcc -std=c17 -O1 -g -fsanitize=thread -pthread lab.c -o tsan_lab && ./tsan_lab`. TSan instruments every shared memory read/write and immediately prints both racing stack traces if even a single unprotected variable lacks a happens-before edge!

---

### 6. Build-It-Yourself Mini-Project Lab

Your starter implements `claim(atomic_uint *p, unsigned limit)` using `atomic_compare_exchange_weak`, calls it twice starting from `used = 2` with `limit = 3`, and prints `1 0 3` (first succeeds, second rejected, final counter 3).

- **Level 1 (Core):** Add a companion `release_slot(atomic_uint *p)` function using a CAS loop that atomically decrements `*p` only when `*p > 0` (preventing unsigned underflow to `UINT_MAX`!).
- **Level 2 (Edge-Case Armor):** Spawn 4 pthreads that each loop 1,000 times claiming and releasing slots against `limit = 2`, tracking an `atomic_uint max_seen` (updated via CAS max-loop!) and asserting `max_seen <= 2` at shutdown.
- **Level 3 (Senior Engineer Upgrade):** Implement a `claim_n(atomic_uint *p, unsigned need, unsigned limit)` batch reservation helper that atomically reserves `need` slots iff `old <= limit && need <= limit - old` (zero overflow even near `UINT_MAX`!), retrying on contention.

**Repair exercise**

The broken starter below uses `<=` instead of `<` in the CAS loop condition, allowing `used` to exceed `limit` (`3 -> 4`)!

```text
while (old <= limit) {
```

Change the loop guard so a claim succeeds only while `old` is strictly below `limit`.

**Target stdout**

```text
1 0 3
```

**Hint:** When `used == 3` and `limit == 3`, all 3 slots are already taken, so the second `claim` must return `0` and leave `used` at `3`.
"""


def lessons():
    return [
        {
            "id": "c-15-processes-pipes-signals",
            "order": 55,
            "language": "c",
            "module": 15,
            "phase": 3,
            "phase_title": "Phase 3 · POSIX I/O, Processes & Atomics",
            "day": 3,
            "sprint_minutes": 45,
            "title": "Process lifetimes, pipe ownership and signal delivery",
            "summary": "Launch a child, redirect its output and distinguish EOF from process termination.",
            "body_md": CH15_BODY,
            "builtins": [
                {"name": "fork", "signature": "pid_t fork(void)", "summary": "Clone the process; returns 0 in child, child PID in parent, -1 on failure."},
                {"name": "pipe", "signature": "int pipe(int p[2])", "summary": "Create a unidirectional kernel byte channel (p[0] read, p[1] write)."},
                {"name": "dup2", "signature": "int dup2(int oldfd, int newfd)", "summary": "Atomically redirect newfd (e.g. STDOUT_FILENO) to refer to oldfd."},
                {"name": "execve", "signature": "int execve(const char *path, char *const argv[], char *const envp[])", "summary": "Replace the current process image with a new program while preserving PID and open fds."},
                {"name": "_exit", "signature": "void _exit(int status)", "summary": "Terminate a child directly in the kernel without flushing inherited parent stdio buffers."},
                {"name": "waitpid", "signature": "pid_t waitpid(pid_t pid, int *status, int opts)", "summary": "Reap a finished child process and inspect status with WIFEXITED / WEXITSTATUS."},
                {"name": "sigaction", "signature": "int sigaction(int sig, const struct sigaction *act, struct sigaction *old)", "summary": "Install a portable signal handler; restrict handler body to async-signal-safe actions."},
            ],
            "starter": CH15_STARTER,
            "quiz": [
                {
                    "id": "c-m15-q1",
                    "kind": "predict",
                    "question": "What return value does `fork()` give inside the newly created child process?",
                    "options": ["-1", "Parent PID", "Child PID", "0"],
                    "answer": 3,
                    "explanation": "`fork()` returns 0 in the child process and the child's positive PID in the parent process.",
                },
                {
                    "id": "c-m15-q2",
                    "kind": "bug",
                    "question": "Why can a parent calling `read(p[0], ...)` hang forever even after the child exits?",
                    "options": ["The parent still holds an open write descriptor (`p[1]`)", "The child closed its write descriptor", "The read buffer is too large", "The child was already reaped"],
                    "answer": 0,
                    "explanation": "A pipe delivers EOF (0) only when EVERY write-end file descriptor across all processes is closed.",
                },
                {
                    "id": "c-m15-q3",
                    "kind": "concept",
                    "question": "Which operation is safe to execute inside a POSIX signal handler?",
                    "options": ["printf", "Setting a `volatile sig_atomic_t` flag", "malloc", "exit"],
                    "answer": 1,
                    "explanation": "`printf`, `malloc`, and `exit` are not async-signal-safe and can deadlock or corrupt library state; write a `volatile sig_atomic_t` flag instead.",
                },
                {
                    "id": "c-m15-q4",
                    "kind": "concept",
                    "question": "When is it valid to inspect `WEXITSTATUS(status)` after `waitpid()`?",
                    "options": ["Right after `fork()`", "When `waitpid()` returns `-1`", "Only after `WIFEXITED(status)` is true", "Only after `WIFSIGNALED(status)` is true"],
                    "answer": 2,
                    "explanation": "`WEXITSTATUS(status)` extracts the child's exit code only when the child terminated normally (`WIFEXITED(status)`).",
                },
                {
                    "id": "c-m15-q5",
                    "kind": "predict",
                    "question": "In the repaired starter, what string does `/bin/echo` receive as `argv[1]`?",
                    "options": ["echo", "/bin/echo", "NULL", "ok"],
                    "answer": 3,
                    "explanation": "`argv[0]` is `\"echo\"`, `argv[1]` is `\"ok\"`, and `argv[2]` is `NULL`.",
                },
            ],
            "syntax_drill": {
                "prompt": "Launch echo with the required argument.",
                "broken_code": CH15_BROKEN,
                "expected_stdout": "ok\n",
            },
        },
        {
            "id": "c-16-pthreads-atomics",
            "order": 56,
            "language": "c",
            "module": 16,
            "phase": 3,
            "phase_title": "Phase 3 · POSIX I/O, Processes & Atomics",
            "day": 4,
            "sprint_minutes": 45,
            "title": "Mutexes, condition variables and atomic publication",
            "summary": "Coordinate a one-slot mailbox and implement a conditional atomic update.",
            "body_md": CH16_BODY,
            "builtins": [
                {"name": "pthread_create", "signature": "int pthread_create(pthread_t *t, const pthread_attr_t *a, fn, void *arg)", "summary": "Spawn a new thread sharing the process address space; always check return == 0."},
                {"name": "pthread_join", "signature": "int pthread_join(pthread_t t, void **ret)", "summary": "Wait for a thread to finish and establish happens-before with its writes."},
                {"name": "pthread_mutex_lock", "signature": "int pthread_mutex_lock(pthread_mutex_t *mu)", "summary": "Acquire exclusive ownership of a mutex to guard shared invariants."},
                {"name": "pthread_cond_wait", "signature": "int pthread_cond_wait(pthread_cond_t *cv, pthread_mutex_t *mu)", "summary": "Atomically unlock mu and sleep until signaled, then re-lock mu; always call in a while loop."},
                {"name": "pthread_cond_signal", "signature": "int pthread_cond_signal(pthread_cond_t *cv)", "summary": "Wake one thread waiting on the condition variable after updating the shared predicate."},
                {"name": "release / acquire", "signature": "memory_order_release / memory_order_acquire", "summary": "Publish prior non-atomic writes from producer to a consumer loading the flag."},
                {"name": "CAS weak", "signature": "atomic_compare_exchange_weak(p, &expected, desired)", "summary": "Atomically replace *p with desired if *p == expected; refreshes expected on failure."},
            ],
            "starter": CH16_STARTER,
            "quiz": [
                {
                    "id": "c-m16-q1",
                    "kind": "concept",
                    "question": "In ISO C17, what does a data race between two threads on a non-atomic object imply?",
                    "options": ["Undefined behavior", "Only a slightly stale value", "Automatic compiler locking", "A guaranteed compile-time error"],
                    "answer": 0,
                    "explanation": "C17 defines any unsynchronized conflicting access where at least one is a write and non-atomic as Undefined Behavior.",
                },
                {
                    "id": "c-m16-q2",
                    "kind": "bug",
                    "question": "Why MUST `pthread_cond_wait(&cv, &mu)` be called inside a `while (!predicate)` loop instead of an `if`?",
                    "options": ["`pthread_cond_wait` never reacquires the mutex", "Wakeups can be spurious or another thread may consume the condition first", "`pthread_cond_signal` resets the predicate", "Mutexes clear local variables"],
                    "answer": 1,
                    "explanation": "POSIX allows spurious wakeups, and another consumer may win the lock first — always re-test the predicate under the held mutex.",
                },
                {
                    "id": "c-m16-q3",
                    "kind": "concept",
                    "question": "Which load pairs with a `memory_order_release` store to make preceding non-atomic writes visible?",
                    "options": ["`memory_order_relaxed`", "Plain non-atomic `int` read", "`memory_order_acquire` reading that store", "`volatile` read"],
                    "answer": 2,
                    "explanation": "An acquire load that observes a release store establishes a synchronizes-with / happens-before edge for all prior writes.",
                },
                {
                    "id": "c-m16-q4",
                    "kind": "predict",
                    "question": "Before `atomic_compare_exchange_weak(p, &expected, 3)`, `expected` is `2` and `*p` is actually `4`. What is `expected` afterward?",
                    "options": ["2", "3", "0", "4"],
                    "answer": 3,
                    "explanation": "When CAS fails because `*p != expected`, it writes the actual observed value (`4`) back into `expected`.",
                },
                {
                    "id": "c-m16-q5",
                    "kind": "predict",
                    "question": "With `used = 2` and `limit = 3`, how many calls to `claim(&used, 3)` succeed?",
                    "options": ["1", "2", "3", "0"],
                    "answer": 0,
                    "explanation": "The first call sees `2 < 3` and transitions `used` to `3` (returns 1); the second sees `3 < 3` is false and returns 0.",
                },
            ],
            "syntax_drill": {
                "prompt": "Reject a claim when the count equals the limit.",
                "broken_code": CH16_BROKEN,
                "expected_stdout": "1 0 3\n",
            },
        },
    ]
