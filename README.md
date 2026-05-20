# ChatAgent — 产品思考伙伴

一个基于 LLM 的产品讨论 Agent，扮演产品经理 + 业务分析师角色，帮助梳理业务目标、用户需求、产品策略。

## 快速开始

```bash
# 创建环境
conda create -n chat python=3.12 -y
conda activate chat
pip install anthropic textual rich pyyaml pytest

# 配置
cp config/default.yaml.example config/default.yaml
# 编辑 config/default.yaml，填入你的 API Key

# 运行
python -m src.cli -t "你的产品话题"
```

## 功能

- **产品讨论**：AI 从用户价值、市场匹配、业务影响等维度质疑和分析你的产品方案
- **Brainstorm 模式**：没思路时输入 `/brainstorm`，Agent 生成多个产品方向供选择
- **流式输出**：Markdown 实时逐字展示，不"卡死"等待
- **收敛可视化**：右侧面板实时追踪讨论成熟度（严重度热力图、维度覆盖、收敛信号灯）
- **文档产出**：讨论收敛后自动生成产品设计文档

## 命令

| 命令 | 说明 |
|------|------|
| `/brainstorm` `/b` | 生成产品方向 |
| `/pick <编号>` | 选定方向 |
| `/help` `/h` | 帮助 |
| `/doc` | 产出文档 |
| `/load <路径>` | 加载参考资料 |

## 许可

MIT
