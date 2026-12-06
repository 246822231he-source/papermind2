"""Optional OpenAI-compatible LLM client.

不配置任何密钥时，core.py 自动使用启发式/规则抽取，作品依然可完整演示。
配置 OPENAI_API_KEY 后，自动切换到真实大模型抽取与问答，默认使用永久免费的
智谱 GLM-4-Flash（OpenAI 兼容接口），无需购买付费额度。
"""

from __future__ import annotations

import json
import os
import urllib.request
from typing import Any, Dict, Optional

# 免费 / 低成本 OpenAI 兼容模型预设。
# 智谱 GLM-4-Flash 与 GLM-4.7-Flash 为永久免费模型（2026 年公开信息）。
FREE_MODEL_PRESETS = {
    "智谱 GLM-4-Flash（永久免费）": {
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "model": "glm-4-flash",
        "signup": "https://open.bigmodel.cn/",
        "note": "永久免费，128K 上下文，中文论文抽取效果好；推荐首选。",
    },
    "智谱 GLM-4.7-Flash（永久免费）": {
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "model": "glm-4.7-flash",
        "signup": "https://open.bigmodel.cn/",
        "note": "永久免费，200K 上下文，长论文更稳；需控制台确认模型可用。",
    },
    "硅基流动 Qwen2.5-7B（永久免费）": {
        "base_url": "https://api.siliconflow.cn/v1",
        "model": "Qwen/Qwen2.5-7B-Instruct",
        "signup": "https://cloud.siliconflow.cn/",
        "note": "9B 以下模型永久免费；国内低延迟。",
    },
    "百度千帆 ERNIE-Speed（永久免费）": {
        "base_url": "https://qianfan.baidubce.com/v2",
        "model": "ernie-speed-128k",
        "signup": "https://console.bce.baidu.com/qianfan/",
        "note": "Speed 系列长期免费；需实名后领取。",
    },
    "OpenAI 官方（付费）": {
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-4o-mini",
        "signup": "https://platform.openai.com/",
        "note": "付费服务，质量稳定；仅在有预算时选择。",
    },
}
DEFAULT_PRESET = "智谱 GLM-4-Flash（永久免费）"


def get_preset(name: str) -> dict:
    """按名称返回模型预设，未知名回退到默认免费模型。"""
    return FREE_MODEL_PRESETS.get(name, FREE_MODEL_PRESETS[DEFAULT_PRESET])


EXTRACT_SCHEMA_HINT = """请只输出 JSON，不要输出解释。字段包括：
title, authors(list), year, abstract, research_problem, task, method_name,
contributions(list), methodology, datasets(list), baselines(list), metrics(list),
main_results(list), limitations(list), future_work(list), related_papers(list),
keywords(list), confidence(dict)。
所有字段值必须来自论文文本，找不到用空字符串或空列表。
重要：title/year/task/method_name 必须是字符串（多个方法用顿号连接），
authors/contributions/datasets/metrics 等标注 (list) 的字段必须是字符串数组。"""


class OpenAICompatibleClient:
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: int = 60,
    ) -> None:
        default = get_preset(os.getenv("LLM_PRESET", DEFAULT_PRESET))
        self.api_key = api_key or os.getenv("OPENAI_API_KEY", "")
        self.base_url = (base_url or os.getenv("OPENAI_BASE_URL") or default["base_url"]).rstrip("/")
        self.model = model or os.getenv("OPENAI_MODEL") or default["model"]
        self.timeout = timeout
        if not self.api_key:
            raise RuntimeError("未配置 API Key（OPENAI_API_KEY）")

    def _chat(self, messages: list, max_tokens: int = 1200) -> str:
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.2,
            "max_tokens": max_tokens,
        }
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"]

    def extract(self, text: str) -> Dict[str, Any]:
        content = self._chat([
            {"role": "system", "content": "你是科研论文结构化抽取助手。" + EXTRACT_SCHEMA_HINT},
            {"role": "user", "content": text[:20000]},
        ])
        start = content.find("{")
        end = content.rfind("}")
        if start < 0 or end <= start:
            raise ValueError("LLM 未返回 JSON")
        return json.loads(content[start:end + 1])

    def answer(self, question: str, context: str) -> str:
        return self._chat([
            {
                "role": "system",
                "content": "你是科研问答助手。只能依据给定证据回答问题，并在关键结论后标注证据编号，如 [1]。",
            },
            {"role": "user", "content": f"问题：{question}\n\n证据：\n{context}"},
        ], max_tokens=800)

    def translate(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """把 JSON 中的英文文本值翻译成中文，保持键名不变。失败时由调用方回退词典。"""
        content = self._chat([
            {
                "role": "system",
                "content": (
                    "你是科研论文翻译助手。把输入 JSON 里的所有英文文本值翻译成通顺的中文，"
                    "专有名词（模型名、数据集名、指标缩写）可保留英文并在括号内补充中文。"
                    "只输出 JSON，键名与列表/字符串结构保持不变，不要输出解释或 Markdown 代码块。"
                ),
            },
            {"role": "user", "content": json.dumps(data, ensure_ascii=False)},
        ], max_tokens=2000)
        start = content.find("{")
        end = content.rfind("}")
        if start < 0 or end <= start:
            raise ValueError("LLM 未返回翻译 JSON")
        result = json.loads(content[start:end + 1])
        if not isinstance(result, dict):
            raise ValueError("LLM 翻译结果不是 JSON 对象")
        return result


def get_llm_client() -> Optional[OpenAICompatibleClient]:
    """返回 None 表示使用内置规则模式。"""
    if not os.getenv("OPENAI_API_KEY"):
        return None
    try:
        return OpenAICompatibleClient()
    except Exception:
        return None
