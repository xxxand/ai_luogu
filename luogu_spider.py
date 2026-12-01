import json
import re
import sys
from urllib.parse import urljoin

import requests

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Referer": "https://www.luogu.com.cn/",
}


def fetch(url):
    with requests.Session() as s:
        s.headers.update(HEADERS)
        resp = s.get(url, timeout=20)
        resp.raise_for_status()
        return resp.text


def save_training(tid):
    html = fetch(f"https://www.luogu.com.cn/training/{tid}")
    m = re.search(r'<script id="lentille-context" type="application/json">(.*?)</script>', html, re.S)
    if not m:
        print("Parse failed: training data not found")
        return
    problems = json.loads(m.group(1))["data"]["training"]["problems"]
    pids = sorted({p["pid"] for p in problems if p["pid"][0] in ("B", "P")}, key=lambda pid: (pid[0], int(pid[1:])))
    with open(f"{tid}.txt", "w", encoding="utf-8") as f:
        f.write("".join(f"{pid}\n" for pid in pids))
    print(f"Saved {tid}.txt")


def main():
    pid = sys.argv[1] if len(sys.argv) > 1 else "P1024"
    if pid.isdigit():
        save_training(pid)
        return
    html = fetch(f"https://www.luogu.com.cn/problem/{pid}")
    m = re.search(r'<script id="lentille-context" type="application/json">(.*?)</script>', html, re.S)
    if not m:
        print("Parse failed: problem data not found")
        return
    problem = json.loads(m.group(1))["data"]["problem"]
    pid = problem["pid"]
    content = problem.get("contenu") or {}
    name = content.get("name", "")
    background = (content.get("background") or "").strip()
    desc = (content.get("description") or "").strip()
    format_in = (content.get("formatI") or "").strip()
    format_out = (content.get("formatO") or "").strip()
    hint = (content.get("hint") or "").strip()
    samples = problem.get("samples") or []
    attachments = problem.get("attachments") or []
    limits = problem.get("limits") or {}
    time_limit = max(limits.get("time") or [0])
    memory_limit = max(limits.get("memory") or [0])

    md = [f"# {pid} {name}"]
    if time_limit or memory_limit:
        parts = []
        if time_limit:
            parts.append(f"时间限制：{time_limit / 1000:.2f}s")
        if memory_limit:
            parts.append(f"内存限制：{memory_limit / 1024:.2f}MB")
        md += ["", " ".join(parts)]
    if background:
        md += ["", "## 题目背景", "", background]
    md += ["", "## 题目描述", "", desc, "", "## 输入格式", "", format_in, "", "## 输出格式", "", format_out]
    for i, (input_data, output_data) in enumerate(samples, 1):
        md += ["", f"## 样例输入 {i}", "", "```", input_data.rstrip(), "```", "", f"## 样例输出 {i}", "", "```", output_data.rstrip(), "```"]
    if hint:
        md += ["", "## 提示", "", hint, ""]
    if attachments:
        md += ["", "## 附件", ""]
        for attachment in attachments:
            filename = attachment.get("filename", "附件")
            download_link = attachment.get("downloadLink") or (
                f"/problem/{pid}/attachment/{attachment['id']}" if attachment.get("id") else ""
            )
            if download_link:
                link = urljoin("https://www.luogu.com.cn", download_link)
                md.append(f"- [{filename}]({link})")

    text = "\n".join(md)
    text = re.sub(r"::anti-ai\[.*?\]", "", text, flags=re.S)
    text = re.sub(r"::anti-ai[^\n]*", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    with open(f"{pid}.md", "w", encoding="utf-8") as f:
        f.write(text)
    print(f"Saved {pid}.md")


if __name__ == "__main__":
    main()
