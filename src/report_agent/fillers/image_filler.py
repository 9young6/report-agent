"""Image filler: render data charts via matplotlib."""
from __future__ import annotations

import hashlib
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from report_agent.core.security import validate_output_path
from report_agent.exceptions import ReportGenerationError
from report_agent.fillers.base import BaseFiller
from report_agent.fillers.registry import register_filler
from report_agent.fillers.schema import FieldSchema

# Chinese font support
plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "WenQuanYi Micro Hei"]
plt.rcParams["axes.unicode_minus"] = False


@register_filler("image")
class ImageFiller(BaseFiller):
    """Load data and render charts via matplotlib, returning Markdown image syntax."""

    META = {
        "label": "图表",
        "description": "用 matplotlib 渲染数据图表",
        "color": "#34D399",
    }

    SCHEMA = [
        FieldSchema(
            name="plot_type",
            field_type="select",
            label="图表类型",
            default="line",
            options=[
                {"value": "line", "label": "折线图"},
                {"value": "bar", "label": "柱状图"},
                {"value": "pie", "label": "饼图"},
                {"value": "scatter", "label": "散点图"},
            ],
        ),
        FieldSchema(
            name="source",
            field_type="string",
            label="数据源",
            placeholder="data.csv 或 {% upstream_name %}",
        ),
        FieldSchema(
            name="source_type",
            field_type="select",
            label="数据源类型",
            default="csv",
            options=[
                {"value": "csv", "label": "CSV"},
                {"value": "excel", "label": "Excel"},
                {"value": "sql", "label": "SQL"},
                {"value": "ref", "label": "引用上游占位符"},
            ],
        ),
        FieldSchema(
            name="x_column",
            field_type="string",
            label="X 轴列",
        ),
        FieldSchema(
            name="y_column",
            field_type="string",
            label="Y 轴列",
        ),
        FieldSchema(
            name="columns",
            field_type="list",
            label="筛选列",
        ),
        FieldSchema(
            name="title",
            field_type="string",
            label="图表标题",
        ),
        FieldSchema(
            name="xlabel",
            field_type="string",
            label="X 轴标签",
        ),
        FieldSchema(
            name="ylabel",
            field_type="string",
            label="Y 轴标签",
        ),
        FieldSchema(
            name="output_dir",
            field_type="string",
            label="输出目录",
            default=".",
        ),
        FieldSchema(
            name="width",
            field_type="string",
            label="图片宽度",
            placeholder="例如 600px 或 80%",
        ),
        FieldSchema(
            name="connection_string",
            field_type="string",
            label="连接字符串",
            placeholder="SQL 数据源时使用",
        ),
        FieldSchema(
            name="sql_query",
            field_type="text",
            label="SQL 查询",
            placeholder="SELECT * FROM table",
        ),
    ]

    async def fill(self, name: str, config: dict) -> str:
        plot_type = config.get("plot_type", "line")
        x_column = config.get("x_column", "")
        y_column = config.get("y_column", "")
        columns = config.get("columns")
        title = config.get("title", name)
        xlabel = config.get("xlabel", x_column)
        ylabel = config.get("ylabel", y_column)
        output_dir = config.get("output_dir", ".")
        output_dir = str(validate_output_path(output_dir))
        width = config.get("width", "")

        if self.generator.mock_mode:
            return f"![{title}]([MOCK IMAGE])"

        df = self.resolve_data_source(config, name)
        if df is None:
            raise ReportGenerationError(
                f"image 类型 '{name}' 需要有效的 'source' 或上游 DataFrame"
            )
        if not isinstance(df, pd.DataFrame):
            raise ReportGenerationError(
                f"image 需要 DataFrame，但得到 {type(df).__name__}"
            )

        if columns:
            available = set(df.columns)
            missing = set(columns) - available
            if missing:
                raise ReportGenerationError(
                    f"image 请求的列不存在: {', '.join(sorted(missing))}\n"
                    f"可用列: {', '.join(df.columns)}"
                )
            df = df[columns]

        # Plot
        fig, ax = plt.subplots(figsize=(10, 6))
        try:
            self._plot(ax, plot_type, df, x_column, y_column)
            ax.set_title(title, fontsize=14)
            ax.set_xlabel(xlabel, fontsize=12)
            ax.set_ylabel(ylabel, fontsize=12)
            if plot_type in ("bar", "line") and len(df) <= 20:
                plt.xticks(rotation=45, ha="right")
            plt.tight_layout()

            # Save
            out_dir = Path(output_dir)
            out_dir.mkdir(parents=True, exist_ok=True)
            filename = f"chart_{hashlib.sha256(name.encode()).hexdigest()[:12]}.png"
            dest = out_dir / filename
            fig.savefig(dest, dpi=150)
        finally:
            plt.close(fig)

        rel = self._make_relative(out_dir, dest)
        return self._md_image(title, str(rel), width)

    @staticmethod
    def _plot(
        ax: plt.Axes,
        plot_type: str,
        df: pd.DataFrame,
        x_column: str,
        y_column: str,
    ) -> None:
        if plot_type == "bar":
            if x_column and y_column and x_column in df.columns and y_column in df.columns:
                ax.bar(df[x_column].astype(str), df[y_column])
            else:
                df.plot.bar(ax=ax)
        elif plot_type == "pie":
            if y_column and y_column in df.columns:
                labels = df[x_column] if x_column and x_column in df.columns else df.index
                ax.pie(df[y_column], labels=labels, autopct="%1.1f%%")
            else:
                df.iloc[:, 0].plot.pie(ax=ax, autopct="%1.1f%%")
        elif plot_type == "scatter":
            if x_column and y_column and x_column in df.columns and y_column in df.columns:
                ax.scatter(df[x_column], df[y_column])
            else:
                df.plot.scatter(ax=ax, x=df.columns[0], y=df.columns[1] if len(df.columns) > 1 else df.columns[0])
        else:
            # Default: line
            if x_column and y_column and x_column in df.columns and y_column in df.columns:
                ax.plot(df[x_column], df[y_column], marker="o")
            else:
                df.plot(ax=ax)

    @staticmethod
    def _make_relative(base_dir: Path, target: Path) -> Path:
        try:
            return target.relative_to(base_dir)
        except ValueError:
            return target

    @staticmethod
    def _md_image(alt: str, path: str, width: str) -> str:
        if width:
            return f'<img src="{path}" alt="{alt}" width="{width}">'
        return f"![{alt}]({path})"
