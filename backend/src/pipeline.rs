use super::*;
use std::collections::BTreeMap;
type Parse<T> = Result<T, &'static str>;
struct Parser {
    tokens: Vec<V>,
    i: usize,
    code: Vec<V>,
    vars: BTreeMap<String, usize>,
    asm: String,
}
impl Parser {
    fn peek(&self) -> &str {
        self.tokens
            .get(self.i)
            .and_then(|v| v["text"].as_str())
            .unwrap_or("")
    }
    fn take(&mut self, s: &str) -> Parse<()> {
        if self.peek() != s {
            return Err("Unexpected token or missing delimiter");
        }
        self.i += 1;
        Ok(())
    }
    fn emit(&mut self, op: &str, arg: Option<&str>, asm: &str) -> Parse<()> {
        if self.code.len() >= 512 {
            return Err("Instruction limit exceeded");
        }
        let mut ins = json!({"op":op});
        if let Some(a) = arg {
            ins["arg"] = json!(a)
        }
        self.code.push(ins);
        self.asm.push_str(asm);
        self.asm.push('\n');
        Ok(())
    }
    fn node(&self, i: usize, kind: &str, value: Option<&str>, children: Vec<V>) -> V {
        let t = &self.tokens[i];
        let mut v = json!({"kind":kind,"line":t["line"],"col":t["col"]});
        if let Some(s) = value {
            v["value"] = json!(s)
        }
        v["children"] = V::Array(children);
        v
    }
    fn expr(&mut self, min: u8, depth: usize) -> Parse<V> {
        if depth > 64 {
            return Err("Expression too deep");
        }
        let i = self.i;
        let s = self.peek().to_string();
        if s.is_empty() {
            return Err("Expected expression");
        }
        self.i += 1;
        let mut left = if s == "(" {
            let n = self.expr(0, depth + 1)?;
            self.take(")")?;
            n
        } else if s.parse::<i32>().is_ok() {
            self.emit(
                "push",
                Some(&s),
                &format!("push {}", s.parse::<i32>().unwrap()),
            )?;
            self.node(i, "integer", Some(&s), vec![])
        } else {
            let addr = self
                .vars
                .get(&s)
                .ok_or("Unknown variable or out-of-range integer")?;
            self.emit(
                "load",
                Some(&s),
                &format!("movsxd rax, DWORD PTR [rbp-{addr}]\npush rax"),
            )?;
            self.node(i, "identifier", Some(&s), vec![])
        };
        loop {
            let (prec, op, instr) = match self.peek() {
                "+" => (1, "add", "add"),
                "-" => (1, "sub", "sub"),
                "*" => (2, "mul", "imul"),
                _ => break,
            };
            if prec < min {
                break;
            }
            let j = self.i;
            let sym = self.peek().to_string();
            self.i += 1;
            let right = self.expr(prec + 1, depth + 1)?;
            self.emit(
                op,
                None,
                &format!("pop rcx\npop rax\n{instr} eax, ecx\njo overflow\ncdqe\npush rax"),
            )?;
            left = self.node(j, "binary", Some(&sym), vec![left, right]);
        }
        Ok(left)
    }
    fn parse(&mut self) -> Parse<V> {
        let mut nodes = vec![];
        while self.i < self.tokens.len() {
            let i = self.i;
            if self.peek() == "let" {
                self.i += 1;
                let name = self.peek().to_string();
                if name.is_empty()
                    || self.tokens[self.i]["kind"] != "identifier"
                    || self.vars.contains_key(&name)
                    || self.vars.len() >= 64
                {
                    return Err("Expected a new variable (maximum 64)");
                }
                self.i += 1;
                self.take("=")?;
                let value = self.expr(0, 0)?;
                self.take(";")?;
                let addr = (self.vars.len() + 1) * 4;
                self.vars.insert(name.clone(), addr);
                self.emit(
                    "store",
                    Some(&name),
                    &format!("pop rax\nmov DWORD PTR [rbp-{addr}], eax"),
                )?;
                nodes.push(self.node(i, "let", Some(&name), vec![value]));
            } else {
                self.take("print")?;
                let value = self.expr(0, 0)?;
                self.take(";")?;
                self.emit(
                    "print",
                    None,
                    "pop rsi\nlea rdi, [rip+fmt]\nxor eax,eax\ncall printf",
                )?;
                nodes.push(self.node(i, "print", None, vec![value]));
            }
        }
        let mut v = json!({"kind":"program","line":1,"col":1});
        v["children"] = V::Array(nodes);
        Ok(v)
    }
}
pub fn run(src: &str) -> R {
    if src.len() > 8192 {
        return Err(LARGE);
    }
    let mut p=Parser{tokens:vec![],i:0,code:vec![],vars:BTreeMap::new(),asm:".intel_syntax noprefix\n.globl main\nfmt: .asciz \"%d\\n\"\nmain:\npush rbp\nmov rbp,rsp\nsub rsp,256\n".into()};
    let mut result =
        json!({"ast":null,"bytecode":[],"trace":[],"stdout":"","assembly":"","diagnostics":[]});
    let mut line = 1;
    let mut col = 1;
    let re = regex::Regex::new(r"[A-Za-z_]\w*|[0-9]+|(?s:.)").unwrap();
    let done = (|| -> Parse<()> {
        for m in re.find_iter(src) {
            let text = m.as_str();
            let ch = text.chars().next().unwrap();
            if ch == '\n' {
                line += 1;
                col = 1;
                continue;
            }
            if !ch.is_whitespace() {
                let kind = if matches!(text, "let" | "print") {
                    "keyword"
                } else if ch.is_ascii_digit() {
                    "integer"
                } else if ch.is_ascii_alphabetic() || ch == '_' {
                    "identifier"
                } else if "=;()+-*".contains(ch) {
                    "symbol"
                } else {
                    p.i = p.tokens.len();
                    return Err("Invalid character");
                };
                p.tokens
                    .push(json!({"kind":kind,"line":line,"col":col,"text":text}));
            }
            col += text.chars().count();
        }
        result["ast"] = p.parse()?;
        result["bytecode"] = V::Array(p.code.clone());
        let mut stack = Vec::<i32>::new();
        let mut locals = BTreeMap::new();
        for (pc, ins) in p.code.iter().enumerate() {
            let arg = ins["arg"].as_str().unwrap_or("");
            match ins["op"].as_str().unwrap() {
                "push" => stack.push(arg.parse().unwrap()),
                "load" => stack.push(locals[arg]),
                "store" => {
                    locals.insert(arg, stack.pop().unwrap());
                }
                "print" => {
                    result["stdout"] = json!(format!(
                        "{}{}\n",
                        result["stdout"].as_str().unwrap(),
                        stack.pop().unwrap()
                    ))
                }
                op => {
                    let b = stack.pop().unwrap();
                    let a = stack.pop().unwrap();
                    stack.push(
                        match op {
                            "add" => a.checked_add(b),
                            "sub" => a.checked_sub(b),
                            _ => a.checked_mul(b),
                        }
                        .ok_or("32-bit arithmetic overflow")?,
                    )
                }
            }
            result["trace"]
                .as_array_mut()
                .unwrap()
                .push(json!({"pc":pc,"stack":stack,"locals":locals}));
        }
        result["assembly"] = json!(format!(
            "{}xor eax,eax\nleave\nret\noverflow:\nud2\n",
            p.asm
        ));
        Ok(())
    })();
    if let Err(message) = done {
        if let Some(t) = p.tokens.get(p.i) {
            line = t["line"].as_u64().unwrap() as usize;
            col = t["col"].as_u64().unwrap() as usize
        }
        result["diagnostics"] =
            json!([{"message":message,"severity":"error","line":line,"col":col}]);
    }
    result["tokens"] = V::Array(p.tokens);
    Ok(result)
}
#[test]
fn precedence() {
    assert_eq!(
        run("let x = 2 + 3 * 4; print x; print (1-2)*3;").unwrap()["stdout"],
        "14\n-3\n"
    );
    for s in ["print 2147483647+1;", "let a = a;", "print (1;"] {
        assert_ne!(run(s).unwrap()["diagnostics"], json!([]));
    }
}
