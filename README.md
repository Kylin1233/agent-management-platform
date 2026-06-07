# AgentHub — 企业级智能体管理平台 MVP

一个最小化的智能体管理平台原型，覆盖统一接入、统一治理、统一运营三大核心能力。

## 功能模块

- **概览仪表盘**：关键指标、状态分布、告警列表
- **注册中心**：智能体资产卡片管理、筛选检索
- **审批管理**：安全检测（提示词注入）+ 风险分级审批
- **运营看板**：调用趋势、排行榜、单体详情

## 快速启动

```bash
pip install -r requirements.txt
streamlit run app.py
```

## 技术栈

Python + Streamlit + SQLite + Plotly
