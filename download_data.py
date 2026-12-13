# -*- coding: utf-8 -*-
import os
import re
import html
import time
import hashlib
import requests

# 文件头魔数 -> 后缀，用来校验下载内容确实是图片
MAGIC = [
    (b"\xff\xd8\xff", "jpg"),
    (b"\x89PNG\r\n\x1a\n", "png"),
    (b"GIF8", "gif"),
    (b"BM", "bmp"),
]


def sniff_suffix(head):
    """按文件头判断图片真实格式，判断不出来返回 None。"""
    for magic, suffix in MAGIC:
        if head.startswith(magic):
            return suffix
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    return None


def detect_suffix(content, content_type, img_url):
    suffix = sniff_suffix(content)
    if suffix:
        return suffix
    if "png" in content_type:
        return "png"
    if "gif" in content_type:
        return "gif"
    if "bmp" in content_type:
        return "bmp"
    if "webp" in content_type:
        return "webp"
    ext = os.path.splitext(img_url.split("?")[0])[1].lstrip(".").lower()
    if ext in ("jpg", "jpeg", "png", "gif", "bmp", "webp"):
        return "jpg" if ext == "jpeg" else ext
    return "jpg"


class BingImageSpider:
    def __init__(self, keyword, queries=None, save_root="./fruit_images"):
        self.word = keyword
        # 一个类别可用多个搜索词扩充样本量
        self.queries = queries if queries else [keyword]
        self.save_dir = os.path.join(save_root, keyword)
        os.makedirs(self.save_dir, exist_ok=True)
        self.count = 0
        self.seen = set()      # 已出现的图片 URL，避免重复下载
        self.hashes = set()    # 已保存图片的 MD5，剔除内容相同的图片
        self.session = requests.Session()
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": "https://cn.bing.com/",
        }
        self.session.headers.update(self.headers)

    def fetch_links(self, query, first):
        """抓取一页搜索结果里的原图地址（murl）。"""
        if first == 1:
            # 先访问搜索页，建立会话、拿到 cookie，否则 async 接口可能返回空
            self.session.get(
                "https://cn.bing.com/images/search",
                params={"q": query},
                timeout=15,
            )
        params = {"q": query, "first": first, "count": 35, "mmasync": 1}
        resp = self.session.get("https://cn.bing.com/images/async", params=params, timeout=15)
        resp.raise_for_status()
        text = resp.text
        # 现在必应把结果 JSON 转义后放在 data 属性里，两种格式都兼容
        links = re.findall(r'murl&quot;:&quot;(.*?)&quot;', text)
        links += re.findall(r'"murl":"(.*?)"', text)
        return [html.unescape(u) for u in links]

    def _prepare_dir(self):
        """整理已下载目录：删除损坏图片和内容重复图片，再重新编号，避免旧文件残留。"""
        names = sorted(
            n for n in os.listdir(self.save_dir)
            if os.path.isfile(os.path.join(self.save_dir, n))
        )
        kept = []
        removed = 0
        for name in names:
            path = os.path.join(self.save_dir, name)
            try:
                with open(path, "rb") as f:
                    head = f.read(64)
            except OSError:
                os.remove(path)
                removed += 1
                continue
            if len(head) < 32 or not sniff_suffix(head):
                os.remove(path)
                removed += 1
                continue
            with open(path, "rb") as f:
                digest = hashlib.md5(f.read()).hexdigest()
            if digest in self.hashes:
                os.remove(path)
                removed += 1
                continue
            self.hashes.add(digest)
            kept.append(name)
        # 两阶段改名，避免 0.jpg 与 0.png 互相覆盖
        pairs = []
        for i, name in enumerate(kept):
            suffix = os.path.splitext(name)[1].lower()
            tmp = f"__tmp_{i}{suffix}"
            os.rename(os.path.join(self.save_dir, name), os.path.join(self.save_dir, tmp))
            pairs.append((tmp, f"{i}{suffix}"))
        for tmp, final in pairs:
            os.rename(os.path.join(self.save_dir, tmp), os.path.join(self.save_dir, final))
        self.count = len(kept)
        if removed:
            print(f"清理旧文件：删除 {removed} 张（损坏或重复），保留 {self.count} 张")

    def download_image(self, img_url):
        if img_url in self.seen:
            return False
        self.seen.add(img_url)
        try:
            resp = self.session.get(
                img_url,
                headers={"Referer": "https://cn.bing.com/"},
                timeout=15,
            )
            if resp.status_code != 200:
                return False
            content = resp.content
            # 过滤图标、缩略图等小图
            if len(content) < 5120:
                return False
            content_type = resp.headers.get("Content-Type", "").lower()
            if content_type and not content_type.startswith("image"):
                return False
            suffix = detect_suffix(content, content_type, img_url)
            if suffix not in ("jpg", "png", "gif", "bmp", "webp"):
                return False
            # 内容相同的图片只保留一张
            digest = hashlib.md5(content).hexdigest()
            if digest in self.hashes:
                return False
            save_path = os.path.join(self.save_dir, f"{self.count}.{suffix}")
            with open(save_path, "wb") as f:
                f.write(content)
            self.hashes.add(digest)
            self.count += 1
            return True
        except Exception:
            return False

    def run(self, limit=200, max_pages=15):
        print(f"=====开始爬取【{self.word}】=====")
        self._prepare_dir()
        if self.count >= limit:
            print(f"【{self.word}】已有{self.count}张，无需继续下载，保存至 {self.save_dir}\n")
            return
        for query in self.queries:
            if self.count >= limit:
                break
            first = 1
            stale = 0
            for _ in range(max_pages):
                if self.count >= limit:
                    break
                links = []
                for attempt in range(2):
                    try:
                        links = self.fetch_links(query, first)
                        break
                    except Exception as e:
                        print(f"请求异常（第{attempt + 1}次）：{e}")
                        time.sleep(1)
                if not links:
                    break
                added = 0
                for img_url in links:
                    if self.count >= limit:
                        break
                    if self.download_image(img_url):
                        added += 1
                    time.sleep(0.05)
                # 连续 3 页没有新增有效图片，说明该搜索词结果已耗尽
                stale = 0 if added else stale + 1
                if stale >= 3 or self.count >= limit:
                    break
                first += 35
                time.sleep(0.3)
        print(f"【{self.word}】下载完成，总共{self.count}张，保存至 {self.save_dir}\n")


if __name__ == "__main__":
    # 每个类别用多个搜索词组合，扩大样本多样性
    TARGET = {
        "桃子": ["桃子", "水蜜桃", "桃子 水果"],
        "香蕉": ["香蕉", "香蕉 水果", "香蕉 一串"],
        "苹果": ["苹果", "红苹果", "苹果 水果"],
        "荔枝": ["荔枝", "新鲜荔枝", "荔枝 水果"],
    }
    LIMIT = 200  # 每个类别目标图片数
    for kw, queries in TARGET.items():
        spider = BingImageSpider(kw, queries=queries)
        spider.run(limit=LIMIT, max_pages=15)
    print("全部图片爬取完毕！")
