"""指标基类定义"""

import pandas as pd
from abc import ABC, abstractmethod


class Indicator(ABC):
    """指标基类"""

    def __init__(self, name: str, params: dict):
        self.name = name
        self.params = params

    @abstractmethod
    def compute(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算指标，返回带指标列的DataFrame"""
        raise NotImplementedError

    @abstractmethod
    def get_plot_data(self) -> dict:
        """获取绘图所需数据"""
        raise NotImplementedError
