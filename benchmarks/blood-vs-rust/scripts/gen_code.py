#!/usr/bin/env python3
from pathlib import Path
import sys, shutil

ROOT = Path(__file__).resolve().parents[1]
MODULES = 10
FUNCS = 50
MASK = (1 << 64) - 1

def generate(base: Path, funcs: int = FUNCS):
    b = base / "blood_app"
    r = base / "rust_app"
    for p in (b, r):
        if p.exists():
            shutil.rmtree(p)
    (b / "src").mkdir(parents=True)
    (r / "src").mkdir(parents=True)
    (b / "package.blood").write_text("\n".join([
        "Package {", '    name: "app"', '    version: "0.1.0"',
        '    src: "src"', '    entry: "app.main"', "}", ""]))
    (r / "Cargo.toml").write_text("\n".join([
        "[package]", 'name = "app"', 'version = "0.1.0"', 'edition = "2021"',
        "", "[dependencies]", ""]))

    for lang in ("blood", "rust"):
        blood = lang == "blood"
        s = "" if blood else ";"
        def write(lines, name):
            (b if blood else r).joinpath("src", name + (".blood" if blood else ".rs")).write_text("\n".join(lines) + "\n")
        for m in range(MODULES):
            L = [f"namespace app.m{m}", ""] if blood else []
            for k in range(funcs):
                idx = m * funcs + k
                c1 = (0x9E3779B97F4A7C15 + idx * 1000003) & MASK
                c2 = (0xBF58476D1CE4E5B9 + idx * 919) & MASK
                c3 = (0x94D049BB133111EB + idx * 313) & MASK
                c4 = 10001 + idx * 97
                sh1 = 7 + idx % 23
                sh2 = 11 + idx % 19
                marker = s + " // EDIT_MARKER" if (m == MODULES // 2 and k == 0) else s
                L += [
                    f"pub fn f{k}(x: u64, n: u64) -> u64 {{",
                    f"    let {'a' if blood else 'mut a'}: u64 = x{s}",
                    f"    let {'i' if blood else 'mut i'}: u64 = 0u64{s}",
                    f"    let salt: u64 = {c4}u64{marker}",
                    "    while i < n {",
                    f"        let b: u64 = a.wrapping_add({c1}u64){s}",
                    f"        let c: u64 = b ^ (b >> {sh1}u64){s}",
                    f"        let d: u64 = c.wrapping_mul({c2}u64){s}",
                    f"        let e: u64 = d ^ (d >> {sh2}u64){s}",
                    "        if (e & 1u64) == 0u64 {",
                    f"            a = e.wrapping_mul({c3}u64).wrapping_add(salt){s}",
                    "        } else {",
                    f"            a = (e ^ (e >> 31u64)).wrapping_add(i){s}",
                    "        }",
                    f"        i = i + 1u64{s}",
                    "    }",
                    "    a",
                    "}",
                    "",
                ]
            L += ["pub fn run(x: u64, n: u64) -> u64 {", f"    let {'acc' if blood else 'mut acc'}: u64 = x{s}"]
            for k in range(funcs):
                L.append(f"    acc = acc ^ f{k}(acc.wrapping_add({k}u64), n){s}")
            L += ["    acc", "}", ""]
            write(L, f"m{m}")
        if blood:
            L = ["namespace app", "", "pub fn main() needs { std.sys.Stdio, std.sys.Env } fails { std.sys.IoError } {",
                 '    let input: str = std.sys.Env.arg(0u64) ?? "12345"',
                 "    let acc: u64 = std.num.parse_u64(input) ?? 12345u64"]
            for m in range(MODULES):
                L.append(f"    acc = app.m{m}.run(acc, 3u64)")
            L += [r'    std.sys.Stdio.write_out("$acc\n")?', "}", ""]
        else:
            L = [f"mod m{m};" for m in range(MODULES)]
            L += ["", "fn main() {",
                  '    let input = std::env::args().nth(1).unwrap_or_else(|| "12345".to_string());',
                  "    let mut acc: u64 = input.parse::<u64>().unwrap_or(12345);"]
            for m in range(MODULES):
                L.append(f"    acc = m{m}::run(acc, 3);")
            L += ['    println!("{}", acc);', "}", ""]
        write(L, "main")
    counts = {}
    for lang, ext in (("blood_app", "*.blood"), ("rust_app", "*.rs")):
        counts[lang] = sum(len(p.read_text().splitlines()) for p in (base / lang / "src").glob(ext))
    return counts

if __name__ == "__main__":
    funcs = int(sys.argv[1]) if len(sys.argv) > 1 else FUNCS
    base = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else ROOT / "projects"
    print(generate(base, funcs))
