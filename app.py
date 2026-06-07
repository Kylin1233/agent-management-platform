import streamlit as st
import pandas as pd
import plotly.express as px
from database import init_db, get_all_agents, get_all_metrics, get_latest_metrics_per_agent
from mock_data import seed_database

st.set_page_config(
    page_title="AgentHub 智能体管理平台",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()
seed_database()

# ── 侧边栏 ──
st.sidebar.title("🤖 AgentHub")
st.sidebar.caption("企业级智能体管理平台 MVP")
st.sidebar.divider()
st.sidebar.markdown("""
**平台理念**
- 📋 统一接入
- 🔒 统一治理
- 📈 统一运营
- ⚙️ 统一管理
""")

# ── 主页：概览仪表盘 ──
st.title("📊 概览仪表盘")
st.caption("企业智能体资产全景视图")

agents = get_all_agents()
all_metrics = get_all_metrics()

total = len(agents)
online = sum(1 for a in agents if a["status"] == "online")
pending = sum(1 for a in agents if a["status"] == "pending")

df_metrics = pd.DataFrame(all_metrics) if all_metrics else pd.DataFrame()
week_calls = int(df_metrics["call_count"].sum()) if not df_metrics.empty else 0

# 告警计算
alerts = []
if not df_metrics.empty:
    latest = get_latest_metrics_per_agent()
    for m in latest:
        if m["call_count"] > 0:
            error_rate = m["error_count"] / m["call_count"]
            if error_rate > 0.10:
                alerts.append({
                    "级别": "🔴 高",
                    "智能体": m["agent_name"],
                    "告警内容": f"错误率 {error_rate:.1%}，超过10%阈值",
                    "部门": m["department"],
                })
            if m["avg_response_ms"] > 2000:
                alerts.append({
                    "级别": "🟡 中",
                    "智能体": m["agent_name"],
                    "告警内容": f"响应时间 {m['avg_response_ms']:.0f}ms，超过2000ms阈值",
                    "部门": m["department"],
                })

# ── 指标卡片 ──
col1, col2, col3, col4 = st.columns(4)
col1.metric("总接入数", total, help="已注册的智能体总数")
col2.metric("在线运行", online, help="当前状态为「已上线」的智能体")
col3.metric("本周调用", f"{week_calls:,}", help="近7天总调用量")
col4.metric("异常告警", f"{len(alerts)} 条", delta=f"{len(alerts)}" if alerts else None,
            delta_color="inverse", help="触发告警规则的异常事件")

st.divider()

# ── 图表区 ──
chart_col1, chart_col2, chart_col3 = st.columns(3)

with chart_col1:
    st.subheader("状态分布")
    status_map = {"online": "已上线", "approved": "已通过", "pending": "待审批", "draft": "草稿", "offline": "已下线"}
    status_counts = pd.DataFrame([{"状态": status_map.get(a["status"], a["status"]), "数量": 1} for a in agents])
    if not status_counts.empty:
        status_agg = status_counts.groupby("状态").sum().reset_index()
        color_map = {"已上线": "#2ecc71", "已通过": "#3498db", "待审批": "#f39c12", "草稿": "#95a5a6", "已下线": "#e74c3c"}
        fig = px.pie(status_agg, names="状态", values="数量",
                     color="状态", color_discrete_map=color_map,
                     hole=0.4)
        fig.update_layout(margin=dict(t=20, b=20, l=20, r=20), height=280,
                          legend=dict(orientation="h", yanchor="bottom", y=-0.2))
        st.plotly_chart(fig, use_container_width=True)

with chart_col2:
    st.subheader("部门分布")
    dept_counts = pd.DataFrame([{"部门": a["department"], "数量": 1} for a in agents])
    if not dept_counts.empty:
        dept_agg = dept_counts.groupby("部门").sum().reset_index().sort_values("数量", ascending=True)
        fig = px.bar(dept_agg, x="数量", y="部门", orientation="h",
                     color_discrete_sequence=["#3498db"])
        fig.update_layout(margin=dict(t=20, b=20, l=20, r=20), height=280,
                          showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

with chart_col3:
    st.subheader("技术栈分布")
    tech_counts = pd.DataFrame([{"技术栈": a["tech_stack"], "数量": 1} for a in agents])
    if not tech_counts.empty:
        tech_agg = tech_counts.groupby("技术栈").sum().reset_index()
        tech_colors = {"Dify": "#6C5CE7", "影刀AIPower": "#00B894", "自研高代码": "#E17055"}
        fig = px.pie(tech_agg, names="技术栈", values="数量",
                     color="技术栈", color_discrete_map=tech_colors,
                     hole=0.4)
        fig.update_layout(margin=dict(t=20, b=20, l=20, r=20), height=280,
                          legend=dict(orientation="h", yanchor="bottom", y=-0.2))
        st.plotly_chart(fig, use_container_width=True)

# ── 告警列表 ──
st.divider()
st.subheader("⚠️ 异常告警")
if alerts:
    df_alerts = pd.DataFrame(alerts)
    st.dataframe(df_alerts, use_container_width=True, hide_index=True)
else:
    st.success("当前无异常告警")

# ── 调用趋势 ──
if not df_metrics.empty:
    st.divider()
    st.subheader("📈 近7天调用量趋势")
    daily = df_metrics.groupby("date").agg({"call_count": "sum", "error_count": "sum"}).reset_index()
    daily.columns = ["日期", "调用量", "错误数"]
    fig = px.line(daily, x="日期", y=["调用量", "错误数"],
                  color_discrete_map={"调用量": "#3498db", "错误数": "#e74c3c"})
    fig.update_layout(margin=dict(t=20, b=20), height=300,
                      legend=dict(orientation="h", yanchor="bottom", y=-0.3),
                      xaxis_title="", yaxis_title="次数")
    st.plotly_chart(fig, use_container_width=True)
