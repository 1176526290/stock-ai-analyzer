"""DeepSeek API调用封装"""

import json
import requests
from utils.config import get_deepseek_api_key, get_deepseek_model


class DeepSeekClient:
    """DeepSeek API 客户端"""

    def __init__(self, api_key: str = None, model: str = None):
        self.api_key = api_key or get_deepseek_api_key()
        self.base_url = "https://api.deepseek.com"
        self.model = model or get_deepseek_model()
        self.temperature = 0.3
        self.timeout = 60

    def analyze(self, data: dict, prompt_template: str) -> str:
        """调用DeepSeek API进行技术分析

        Args:
            data: 包含股票数据、指标数据、分析结果的字典
            prompt_template: 提示词模板

        Returns:
            AI分析报告文本

        Raises:
            ConnectionError: API网络不可达
            TimeoutError: 请求超时
            ValueError: API Key无效或余额不足
        """
        prompt = prompt_template.format(**data)

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": "你是一个资深的股票技术分析师，擅长通过技术指标和市场数据进行分析。"},
                {"role": "user", "content": prompt},
            ],
            "temperature": self.temperature,
            "stream": False,
        }

        try:
            resp = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=self.timeout,
            )
        except requests.exceptions.ConnectionError:
            raise ConnectionError("无法连接到DeepSeek API，请检查网络连接")
        except requests.exceptions.Timeout:
            raise TimeoutError("请求超时，请稍后重试")

        if resp.status_code == 401:
            raise ValueError("API Key无效，请检查配置")
        if resp.status_code == 402:
            raise ValueError("API余额不足")
        if resp.status_code != 200:
            raise ValueError(f"API返回错误: {resp.status_code} - {resp.text}")

        result = resp.json()
        return result["choices"][0]["message"]["content"]

    def stream_analyze(self, data: dict, prompt_template: str):
        """流式调用，逐步返回分析结果"""
        prompt = prompt_template.format(**data)

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": "你是一个资深的股票技术分析师，擅长通过技术指标和市场数据进行分析。"},
                {"role": "user", "content": prompt},
            ],
            "temperature": self.temperature,
            "stream": True,
        }

        try:
            resp = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=self.timeout,
                stream=True,
            )
        except requests.exceptions.ConnectionError:
            raise ConnectionError("无法连接到DeepSeek API，请检查网络连接")
        except requests.exceptions.Timeout:
            raise TimeoutError("请求超时，请稍后重试")

        if resp.status_code == 401:
            raise ValueError("API Key无效，请检查配置")
        if resp.status_code == 402:
            raise ValueError("API余额不足")
        if resp.status_code != 200:
            raise ValueError(f"API返回错误: {resp.status_code}")

        for line in resp.iter_lines():
            if line:
                try:
                    line = line.decode("utf-8")
                except UnicodeDecodeError:
                    continue
                if line.startswith("data: "):
                    data_str = line[6:]
                    if data_str.strip() == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data_str)
                        content = chunk["choices"][0]["delta"].get("content", "")
                        if content:
                            yield content
                    except json.JSONDecodeError:
                        continue
