#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import time
import json
import random
import subprocess
from urllib.parse import quote
from DrissionPage import ChromiumOptions, ChromiumPage

# ================== 可改参数 ==================
KEYWORD = "杭州 西湖 机位"

# 你机器上的 Edge 路径（确保存在）
BROWSER_PATH = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
# 如果是 64 位 Edge，请改成：
# BROWSER_PATH = r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"

# 独立用户数据目录（避免占用你日常 Edge）
USER_DATA_DIR = os.path.abspath("./xhs_user")

# 启动前是否强制清理残留 Edge 进程（避免连接失败/卡新标签页）
KILL_EDGE_BEFORE_START = True

MAX_SCROLLS = 8          # 先小一点验证
OUT_FILE = "results.json"

SCROLL_PAUSE_MIN = 0.6
SCROLL_PAUSE_MAX = 1.5
SAVE_EVERY = 4


# ================== 小工具 ==================
def kill_edge():
    try:
        subprocess.run(["taskkill", "/F", "/IM", "msedge.exe"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
    except Exception:
        pass

def ensure_dir(p):
    os.makedirs(p, exist_ok=True)

def random_sleep(a=SCROLL_PAUSE_MIN, b=SCROLL_PAUSE_MAX):
    t = random.uniform(a, b)
    time.sleep(t)
    return t

def double_encode_keyword(keyword: str) -> str:
    step1 = quote(keyword.encode('utf-8'))
    try:
        step2 = quote(step1.encode('gb2312'))
    except Exception:
        step2 = quote(keyword)
    return step2


# ================== 浏览器 & 登录 ==================
def build_page():
    if KILL_EDGE_BEFORE_START:
        kill_edge()
        time.sleep(0.6)

    ensure_dir(USER_DATA_DIR)
    co = ChromiumOptions()

    # 指定浏览器与独立 profile
    if BROWSER_PATH:
        co.set_browser_path(BROWSER_PATH)
    co.set_user_data_path(USER_DATA_DIR)

    # v4.1.1.2 没有 set_automation；保持常规启动即可
    co.headless(False)
    co.set_argument("--window-size=1280,900")
    co.set_argument("--no-first-run")
    co.set_argument("--no-default-browser-check")

    page = ChromiumPage(co)
    return page

def _is_xhs_loaded(page):
    try:
        u = (page.url or "")
        t = (page.title or "")
        return ("xiaohongshu.com" in u) and ("登录" not in t)
    except Exception:
        return False

def _navigate_with_retries(page, url, tries=4, wait=8):
    for _ in range(tries):
        try:
            page.get(url)
            page.wait.doc_loaded(timeout=wait)
        except Exception:
            time.sleep(1)
        try:
            ok = page.run_js("return document.readyState") or ""
            if ok:
                return True
        except Exception:
            pass
        time.sleep(1.0)
    return False

def ensure_logged_in(page, total_wait=90):
    print("[*] 打开小红书首页…")
    _navigate_with_retries(page, "https://www.xiaohongshu.com/", tries=3, wait=8)
    if not _is_xhs_loaded(page):
        _navigate_with_retries(page, "https://www.xiaohongshu.com/explore", tries=3, wait=8)

    if _is_xhs_loaded(page):
        try: page.save_cookies()
        except: pass
        print("[*] 已进入首页/探索页。")
        return

    print("[*] 如未出现登录，请在弹出的浏览器窗口里手动登录小红书（扫码/短信均可）。")
    print(f"[*] 我会在 {total_wait}s 内每 3s 轮询一次状态。")
    deadline = time.time() + total_wait
    while time.time() < deadline:
        _navigate_with_retries(page, "https://www.xiaohongshu.com/explore", tries=1, wait=6)
        if _is_xhs_loaded(page):
            try: page.save_cookies()
            except: pass
            print("[*] 检测到已登录。")
            return
        time.sleep(3)

    print("[!] 未检测到登录，也继续后续流程（可能会被重定向或空结果）。")


# ================== 采集逻辑 ==================
def build_search_url(keyword: str) -> str:
    enc = double_encode_keyword(keyword)
    return f"https://www.xiaohongshu.com/search_result?keyword={enc}&source=websearch"

def get_info_from_page(page: ChromiumPage):
    res = []
    try:
        container = page.ele(".feeds-page", timeout=2)
        sections = (container.eles(".note-item") if container else []) or page.eles(".note-item", timeout=2)
    except Exception:
        sections = []

    for sec in sections or []:
        try:
            link = None
            try:
                a = sec.ele("tag:a", timeout=0)
                link = a.link
            except Exception:
                try:
                    a2 = sec.ele("a", timeout=0); link = a2.link
                except Exception:
                    pass

            title = author = like = ""
            try:
                footer = sec.ele(".footer", timeout=0)
                if footer:
                    try: title  = footer.ele(".title", timeout=0).text or ""
                    except: pass
                    try: author = footer.ele(".author", timeout=0).text or ""
                    except: pass
                    try: like   = footer.ele(".like-wrapper", timeout=0).text or ""
                    except:
                        try: like = footer.ele(".like-num", timeout=0).text or ""
                        except: pass
            except Exception:
                try: title = sec.ele(".title", timeout=0).text or ""
                except: pass

            res.append({
                "link": (link or "").strip(),
                "title": (title or "").strip(),
                "author": (author or "").strip(),
                "like": (like or "").strip()
            })
        except Exception:
            continue
    return res

def page_scroll_down(page: ChromiumPage):
    random_sleep()
    try:
        page.scroll.to_bottom()
    except Exception:
        page.run_js("window.scrollTo(0, document.body.scrollHeight);")

def crawl(keyword: str, max_scrolls=MAX_SCROLLS, out_file=OUT_FILE):
    page = build_page()
    try:
        ensure_logged_in(page)

        url = build_search_url(keyword)
        print("[*] 打开搜索页：", url)
        _navigate_with_retries(page, url, tries=4, wait=10)

        # 轻推一次触发首屏瀑布
        try:
            page_scroll_down(page)
            time.sleep(1)
        except Exception:
            pass

        seen, contents = set(), []
        if os.path.exists(out_file):
            try:
                with open(out_file, "r", encoding="utf-8") as f:
                    old = json.load(f)
                    for e in old:
                        if e.get("link"): seen.add(e["link"])
                    contents = old
            except Exception:
                pass

        for i in range(max_scrolls):
            print(f"\n--- scroll {i+1}/{max_scrolls} ---")
            items = get_info_from_page(page)
            print(f"解析到 {len(items)} 条（本次）")
            new_cnt = 0
            for it in items:
                lk = it.get("link")
                if not lk or lk in seen: continue
                seen.add(lk); contents.append(it); new_cnt += 1
            print(f"新增 {new_cnt} 条，累计 {len(contents)} 条。")

            if (i + 1) % SAVE_EVERY == 0 or i == max_scrolls - 1:
                with open(out_file, "w", encoding="utf-8") as f:
                    json.dump(contents, f, ensure_ascii=False, indent=2)
                print(f"已保存：{out_file}（{len(contents)} 条）")

            page_scroll_down(page)
            time.sleep(random.uniform(0.8, 2.0))

        print("\n[*] 任务完成，总计：", len(contents))
        return contents
    finally:
        try: page.close()
        except: pass


# ================== 入口 ==================
if __name__ == "__main__":
    print("=== Xiaohongshu Crawler (DrissionPage v4) ===")
    print("Keyword:", KEYWORD)
    crawl(KEYWORD, max_scrolls=MAX_SCROLLS, out_file=OUT_FILE)
    print("Done ->", OUT_FILE)
