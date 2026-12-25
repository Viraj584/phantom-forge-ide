"""Run after cargo build --release on a host with Bubblewrap enabled."""
import json
import os
import subprocess
import tempfile
import time
import urllib.request
from urllib.error import HTTPError

origin = "http://127.0.0.1:24317"

def request(path, body=None, method=None):
    req = urllib.request.Request(origin + "/api/" + path,
        None if body is None else json.dumps(body).encode(),
        {"Content-Type":"application/json", "Cookie":"phantom_session=test", "Origin":origin},
        method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            return json.loads(response.read() or "null")
    except HTTPError as exc:
        print(path, exc.read())
        raise

def exercise():
    for _ in range(100):
        try:
            if request("health"):
                break
        except OSError:
            time.sleep(.05)
    for headers, status in [({},401), ({"Cookie":"phantom_session=test","Origin":"http://example.invalid"},403)]:
        try:
            urllib.request.urlopen(urllib.request.Request(origin + "/api/languages",headers=headers))
            raise AssertionError("Unexpected access")
        except HTTPError as exc:
            assert exc.code == status
            assert json.loads(exc.read())["request_id"] == exc.headers["X-Request-Id"]
    for info in request("languages")["languages"]:
        lang = info["id"]
        data = dict(language=lang, source=info["example"])
        result = request("run", data)
        print(lang, result["exit_code"], result["stderr"][:300])
        assert result["exit_code"] == 0
        if info["xray"]:
            asm = request("xray", data)
            print("mapped", sum(bool(x["source_line"]) for x in asm["assembly"]),asm["diagnostics"][:1])
            assert any(x["source_line"] for x in asm["assembly"])
        if info["debug"]:
            trace = request("debug/step", data)
            assert len(trace["snapshots"]) == 2, trace
            assert len(trace["snapshots"][0]["stack"]) == 16
    assert request("run",dict(language="python",source="while True: pass",timeout_ms=150))["timed_out"]
    flood = request("run",dict(language="python",source="print('a'*2000000)"))
    assert flood["truncated"] and len(flood["stdout"]) <= 1048576
    err = request("run",dict(language="c",source="int main(){ return oops; }"))
    assert err["diagnostics"][0]["line"]==1
    assert request("pipeline",dict(source="let x = 2 + 3 * 4; print x;"))["stdout"]=="14\n"
    request("file",dict(path="demo",content="hi"),"PUT")
    assert request("file?path=demo")["content"]=="hi"
    assert request("files?limit=1")["items"]
    request("file?path=demo",method="DELETE")
    request("progress",dict(lesson_id=request("curriculum")["items"][0]["id"]))
    for kind, key in [("practice","practice_id"),("boss-exams","exam_id")]:
        data = dict(language="python",source="print('Hello')")
        data[key] = request(kind)["items"][0]["id"]
        assert request(kind+"/grade",data)["passed"]
    for days in [3,7,14,30,30]:
        review=request("practice/grade",dict(practice_id="hello",language="python",source="print('Hello')"))["review"]
        assert review["interval_days"]==days
    assert request("practice/grade",dict(practice_id="hello",language="python",source="pass"))["review"]["streak"]==0
    item = request("projects")["items"][0]
    inst = request("projects/scaffold",dict(project_id=item["id"],path="demo"))
    key = dict(instance_id=inst["instance_id"])
    assert request("projects/milestone/verify",dict(**key,milestone_id="hello"))["passed"]
    assert request("projects/export-git",key)["commit"]
    request("deadlines",dict(title="Test",due_at="2027-01-01T00:00:00.000Z"))
    assert len(request("progress")["completed"]) == 4
    subprocess.run(["node","-e", """
    const s = new WebSocket("ws://127.0.0.1:24317/ws/pty", {headers: {Origin: "http://127.0.0.1:24317", Cookie: "phantom_session=test"}});
    s.onmessage = e => {
        const msg = JSON.parse(e.data);
        if(msg.type==='ready') s.send(JSON.stringify({type:'input',data:'echo $((40+2)); exit\\n'}));
        if(msg.type==='output' && msg.data.includes('42')) process.exit(0);
    };
    setTimeout(()=>process.exit(1),3000);
    """],check=True)

with tempfile.TemporaryDirectory() as root:
    server = subprocess.Popen([os.getenv("PHANTOM_TEST_BIN","target/release/phantom-ide-backend")],env=dict(os.environ,
        PHANTOM_PORT="24317", PHANTOM_STATE_DIR=root+"/state", PHANTOM_WORKSPACE=root+"/work",
        PHANTOM_CONTENT_DIR=root+"/content", PHANTOM_SESSION_TOKEN="test"))
    try:
        exercise()
    finally:
        server.terminate()
        server.wait(timeout=7)
