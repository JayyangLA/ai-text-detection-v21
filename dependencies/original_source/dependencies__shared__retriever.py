# -*- coding: utf-8 -*-
"""BM25 检索器（中文 bigram 分词，零依赖）。

给 RAG 模块用：根据任务 query，从语料库里召回最相关的 top-k 篇文档。
中文没有空格分词，这里用「相邻两个汉字组成一个 bigram」来切词，
英文/数字按连续字母数字切词。对小型语料库足够用，且不依赖 jieba 等第三方包。
"""

import json
import re
from math import log


def tokenize_zh(text: str) -> list:
    """中文 bigram 分词。

    例：'机器学习' -> ['机器', '器学', '学习']
    英文/数字按连续字母数字序列切词（先转小写）。
    """
    text = text.lower()
    tokens = []
    for i in range(len(text) - 1):
        a, b = text[i], text[i + 1]
        if "\u4e00" <= a <= "\u9fff" and "\u4e00" <= b <= "\u9fff":
            tokens.append(a + b)
    tokens += re.findall(r"[a-z0-9]+", text)
    return tokens


class BM25:
    """经典 BM25 算法。k1=1.5、b=0.75 是常用默认参数。"""

    def __init__(self, items: list, k1: float = 1.5, b: float = 0.75):
        # items: list of {"id": str, "text": str}
        self.items = items
        self.ids = [it.get("id", f"doc{i}") for i, it in enumerate(items)]
        self.docs = [it["text"] for it in items]
        self.k1 = k1
        self.b = b

        self.doc_tokens = [tokenize_zh(d) for d in self.docs]
        self.doc_len = [len(t) for t in self.doc_tokens]
        self.N = len(self.docs)
        self.avgdl = sum(self.doc_len) / max(1, self.N)

        # 文档频率 df[t] = 包含 token t 的文档数
        self.df = {}
        for toks in self.doc_tokens:
            for t in set(toks):
                self.df[t] = self.df.get(t, 0) + 1

    def _score(self, query: str, idx: int) -> float:
        q_tokens = tokenize_zh(query)
        doc_tokens = self.doc_tokens[idx]
        dl = self.doc_len[idx]

        tf = {}
        for t in doc_tokens:
            tf[t] = tf.get(t, 0) + 1

        s = 0.0
        for t in q_tokens:
            if t not in self.df:
                continue
            idf = log((self.N - self.df[t] + 0.5) / (self.df[t] + 0.5) + 1.0)
            f = tf.get(t, 0)
            if f == 0:
                continue
            denom = f + self.k1 * (1 - self.b + self.b * dl / self.avgdl)
            s += idf * (f * (self.k1 + 1)) / denom
        return s

    def search(self, query: str, top_k: int = 3) -> list:
        """返回 top_k 篇相关文档，每篇 {id, text, score}；只返回 score>0 的。"""
        scored = [(self._score(query, i), i) for i in range(self.N)]
        scored.sort(key=lambda x: -x[0])
        return [
            {"id": self.ids[i], "text": self.docs[i], "score": round(sc, 4)}
            for sc, i in scored[:top_k]
            if sc > 0
        ]


def load_corpus(path: str) -> list:
    """从 jsonl 加载语料，每行 {"id": ..., "text": ...}。"""
    items = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                items.append(json.loads(line))
    return items
