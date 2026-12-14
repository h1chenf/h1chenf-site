#!/usr/bin/env python3
"""Tripo3D API v3 命令行（只用标准库）。

密钥只从环境变量 TRIPO_API_KEY 读取，绝不写进文件或命令行参数。
文档：https://developers.tripo3d.com/en/docs/quick-start

子命令：
  balance                                  查余额（不扣费，用来验证密钥）
  text  "提示词" [--face-limit N] [--smart-low-poly] [--no-texture]
  image 图片.png [--face-limit N] [--smart-low-poly] [--no-texture]
  rig-check <task_id>
  rig   <task_id> [--spec tripo|mixamo] [--rig-type biped]
  retarget <task_id> --anim preset:walk --anim preset:idle
  status <task_id>
  download <task_id> --out 目录

生成类命令默认会等任务结束并把模型下载到 --out（默认 ./tripo_out）。
加 --dry-run 只打印将要发送的请求，不联网、不扣费。

模型版本：Tripo 会更新版本号，用 --model 覆盖；默认值取自 2026-12 的文档。
"""

import argparse
import json
import mimetypes
import os
import sys
import time
import urllib.error
import urllib.request
import uuid

BASE = os.environ.get("TRIPO_API_BASE", "https://openapi.tripo3d.com/v3")
DEFAULT_GEN_MODEL = "v3.1-20260211"
DEFAULT_RIG_MODEL = "v3.0-20260909"
TERMINAL = {"success", "failed", "cancelled", "banned", "expired"}


def key():
    k = os.environ.get("TRIPO_API_KEY", "").strip()
    if not k:
        sys.exit("缺少环境变量 TRIPO_API_KEY（在云端环境的环境变量/密钥设置里配置，不要贴进聊天）")
    return k


def request(method, path, body=None, data=None, content_type=None, dry=False):
    url = BASE + path
    if dry:
        print(f"[dry-run] {method} {url}")
        if body is not None:
            print(json.dumps(body, ensure_ascii=False, indent=2))
        return {"data": {"task_id": "DRY_RUN"}}
    headers = {"Authorization": f"Bearer {key()}"}
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    elif content_type:
        headers["Content-Type"] = content_type
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            resp = json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code} {path}: {e.read().decode(errors='replace')[:500]}")
    if resp.get("code") != 0:
        sys.exit(f"API 错误 {path}: {json.dumps(resp, ensure_ascii=False)[:500]}")
    return resp


def upload(path, dry):
    if dry:
        print(f"[dry-run] POST {BASE}/files  (multipart file={path})")
        return "DRY_FILE_TOKEN"
    boundary = uuid.uuid4().hex
    ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
    with open(path, "rb") as f:
        payload = f.read()
    body = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
        f"filename=\"{os.path.basename(path)}\"\r\nContent-Type: {ctype}\r\n\r\n"
    ).encode() + payload + f"\r\n--{boundary}--\r\n".encode()
    resp = request("POST", "/files", data=body,
                   content_type=f"multipart/form-data; boundary={boundary}")
    return resp["data"]["file_token"]


def wait(task_id, timeout=1800):
    start = time.time()
    while True:
        d = request("GET", f"/tasks/{task_id}")["data"]
        st = d.get("status")
        print(f"  {task_id} {st} {d.get('progress', 0)}%", flush=True)
        if st in TERMINAL:
            return d
        if time.time() - start > timeout:
            sys.exit(f"等待超时（{timeout}s），稍后用 status {task_id} 查询")
        time.sleep(3)


def download(d, out):
    os.makedirs(out, exist_ok=True)
    if d.get("status") != "success":
        sys.exit(f"任务未成功：{d.get('status')} {d.get('error_code')} {d.get('error_message')}")
    saved = []
    for name, url in (d.get("output") or {}).items():
        if isinstance(url, str) and url.startswith("http"):
            ext = os.path.splitext(url.split("?")[0])[1] or ".bin"
            dest = os.path.join(out, f"{d['task_id']}_{name}{ext}")
            urllib.request.urlretrieve(url, dest)
            saved.append(dest)
    print(f"credits_consumed={d.get('credits_consumed')} cost={d.get('cost_amount')} {d.get('currency', '')}")
    for s in saved:
        print("saved", s)


def run_task(path, body, a):
    resp = request("POST", path, body=body, dry=a.dry_run)
    tid = resp["data"]["task_id"]
    print("task_id", tid)
    if a.dry_run or a.no_wait:
        return
    download(wait(tid), a.out)


def gen_body(a):
    b = {"model": a.model or DEFAULT_GEN_MODEL, "texture": not a.no_texture,
         "pbr": False}
    if a.face_limit:
        b["face_limit"] = a.face_limit
    if a.smart_low_poly:
        b["smart_low_poly"] = True
    return b


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--no-wait", action="store_true")
    p.add_argument("--out", default="tripo_out")
    p.add_argument("--model")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("balance")
    for name in ("text", "image"):
        s = sub.add_parser(name)
        s.add_argument("input")
        s.add_argument("--face-limit", type=int)
        s.add_argument("--smart-low-poly", action="store_true")
        s.add_argument("--no-texture", action="store_true")
        s.add_argument("--negative")
    s = sub.add_parser("rig-check"); s.add_argument("task_id")
    s = sub.add_parser("rig"); s.add_argument("task_id")
    s.add_argument("--spec", default="tripo"); s.add_argument("--rig-type", default="biped")
    s = sub.add_parser("retarget"); s.add_argument("task_id")
    s.add_argument("--anim", action="append", required=True)
    s = sub.add_parser("status"); s.add_argument("task_id")
    s = sub.add_parser("download"); s.add_argument("task_id")
    # 允许子命令后面也写全局参数
    for sp in sub.choices.values():
        sp.add_argument("--dry-run", action="store_true", default=argparse.SUPPRESS)
        sp.add_argument("--no-wait", action="store_true", default=argparse.SUPPRESS)
        sp.add_argument("--out", default=argparse.SUPPRESS)
        sp.add_argument("--model", default=argparse.SUPPRESS)
    a = p.parse_args()

    if a.cmd == "balance":
        d = request("GET", "/account/balance", dry=a.dry_run)["data"]
        print(json.dumps(d, ensure_ascii=False))
    elif a.cmd == "text":
        b = gen_body(a); b["prompt"] = a.input
        if a.negative:
            b["negative_prompt"] = a.negative
        run_task("/generation/text-to-model", b, a)
    elif a.cmd == "image":
        b = gen_body(a); b["input"] = upload(a.input, a.dry_run)
        run_task("/generation/image-to-model", b, a)
    elif a.cmd == "rig-check":
        resp = request("POST", "/animations/rig-check", body={"input": a.task_id}, dry=a.dry_run)
        tid = resp["data"]["task_id"]
        if not a.dry_run:
            d = wait(tid)
            print(json.dumps(d.get("output"), ensure_ascii=False))
    elif a.cmd == "rig":
        run_task("/animations/rig", {"input": a.task_id, "model": a.model or DEFAULT_RIG_MODEL,
                                     "rig_type": a.rig_type, "spec": a.spec, "out_format": "glb"}, a)
    elif a.cmd == "retarget":
        run_task("/animations/retarget", {"input": a.task_id, "animations": a.anim}, a)
    elif a.cmd == "status":
        print(json.dumps(request("GET", f"/tasks/{a.task_id}")["data"], ensure_ascii=False, indent=2))
    elif a.cmd == "download":
        download(request("GET", f"/tasks/{a.task_id}")["data"], a.out)


if __name__ == "__main__":
    main()
