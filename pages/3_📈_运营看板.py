import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from database import (
    init_db, get_all_agents, get_all_metrics,
    get_metrics_by_agent, get_latest_metrics_per_agent,
    get_security_report, get_audit_logs,
)
from mock_data import seed_database

init_db()
seed_database()

st.title("📈 运营监控看板")
st.caption("统一运营 — 智能体运行数据全览")

agents = get_all_agents()
online_agents = [a for a in agents if a["status"] == "online"]
all_metrics = get_all_metrics()
df_all = pd.DataFrame(all_metrics) if all_metrics else pd.DataFrame()

# ── 整体概览 ──
if not df_all.empty:
    latest = get_latest_metrics_per_agent()
    df_latest = pd.DataFrame(latest)

    total_calls = int(df_all["call_count"].sum())
    total_errors = int(df_all["error_count"].sum())
    overall_error_rate = total_errors / total_calls if total_calls > 0 else 0
    avg_response = df_all["avg_response_ms"].mean()
    avg_satisfaction = df_all["satisfaction"].mean()

    m_col1, m_col2, m_col3, m_col4 = st.columns(4)
    m_col1.metric("7日总调用量", f"{total_calls:,}")
    m_col2.metric("整体错误率", f"{overall_error_rate:.1%}")
    m_col3.metric("平均响应时间", f"{avg_response:.0f}ms")
    m_col4.metric("平均满意度", f"{avg_satisfaction:.1f}/5.0")

    st.divider()

    # ── 调用量趋势 ──
    st.subheader("📊 调用量与错误趋势（近7天）")
    daily = df_all.groupby("date").agg({
        "call_count": "sum",
        "error_count": "sum",
        "success_count": "sum",
    }).reset_index()

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=daily["date"], y=daily["call_count"],
        name="总调用量", line=dict(color="#3498db", width=3),
        fill="tozeroy", fillcolor="rgba(52,152,219,0.1)",
    ))
    fig.add_trace(go.Scatter(
        x=daily["date"], y=daily["error_count"],
        name="错误数", line=dict(color="#e74c3c", width=2, dash="dash"),
    ))
    fig.update_layout(
        margin=dict(t=10, b=10, l=10, r=10), height=300,
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        xaxis_title="", yaxis_title="次数",
    )
    st.plotly_chart(fig, use_container_width=True)

    # ── 排行榜 ──
    st.divider()
    rank_col1, rank_col2 = st.columns(2)

    with rank_col1:
        st.subheader("🔥 调用量 TOP 5")
        if not df_latest.empty:
            top_calls = df_latest.nlargest(5, "call_count")[["agent_name", "department", "call_count"]]
            top_calls.columns = ["智能体", "部门", "日调用量"]
            fig = px.bar(top_calls, x="日调用量", y="智能体", orientation="h",
                         color_discrete_sequence=["#3498db"],
                         text="日调用量")
            fig.update_layout(margin=dict(t=10, b=10, l=10, r=10), height=250,
                              showlegend=False, yaxis=dict(autorange="reversed"))
            fig.update_traces(textposition="outside")
            st.plotly_chart(fig, use_container_width=True)

    with rank_col2:
        st.subheader("⚠️ 错误率 TOP 5")
        if not df_latest.empty:
            df_latest["error_rate"] = df_latest.apply(
                lambda r: r["error_count"] / r["call_count"] if r["call_count"] > 0 else 0, axis=1
            )
            top_errors = df_latest.nlargest(5, "error_rate")[["agent_name", "department", "error_rate"]]
            top_errors.columns = ["智能体", "部门", "错误率"]
            top_errors["错误率显示"] = top_errors["错误率"].apply(lambda x: f"{x:.1%}")
            colors = ["#e74c3c" if x > 0.1 else "#f39c12" if x > 0.05 else "#2ecc71" for x in top_errors["错误率"]]
            fig = px.bar(top_errors, x="错误率", y="智能体", orientation="h",
                         color_discrete_sequence=["#e74c3c"],
                         text="错误率显示")
            fig.update_layout(margin=dict(t=10, b=10, l=10, r=10), height=250,
                              showlegend=False, yaxis=dict(autorange="reversed"),
                              xaxis=dict(tickformat=".0%"))
            fig.update_traces(textposition="outside")
            st.plotly_chart(fig, use_container_width=True)

    # ── 单智能体详情 ──
    st.divider()
    st.subheader("🔎 单智能体详情")

    agent_names = {a["id"]: f"{a['name']} ({a['department']})" for a in online_agents}
    if agent_names:
        selected_id = st.selectbox(
            "选择智能体",
            options=list(agent_names.keys()),
            format_func=lambda x: agent_names[x],
        )

        agent_info = next((a for a in agents if a["id"] == selected_id), None)
        agent_metrics = get_metrics_by_agent(selected_id)

        if agent_info and agent_metrics:
            df_agent = pd.DataFrame(agent_metrics)

            # 基本信息卡片
            info_col1, info_col2, info_col3, info_col4 = st.columns(4)
            info_col1.markdown(f"**负责人**: {agent_info['owner']}")
            info_col2.markdown(f"**技术栈**: {agent_info['tech_stack']}")
            info_col3.markdown(f"**类型**: {agent_info['agent_type']}")
            risk_colors = {"高": "red", "中": "orange", "低": "green"}
            info_col4.markdown(f"**风险等级**: :{risk_colors.get(agent_info['risk_level'], 'gray')}[{agent_info['risk_level']}]")

            # 指标趋势
            metric_tab1, metric_tab2, metric_tab3 = st.tabs(["调用趋势", "性能指标", "安全与日志"])

            with metric_tab1:
                fig = go.Figure()
                fig.add_trace(go.Bar(x=df_agent["date"], y=df_agent["success_count"],
                                     name="成功", marker_color="#2ecc71"))
                fig.add_trace(go.Bar(x=df_agent["date"], y=df_agent["error_count"],
                                     name="错误", marker_color="#e74c3c"))
                fig.update_layout(barmode="stack", margin=dict(t=10, b=10), height=280,
                                  legend=dict(orientation="h"), xaxis_title="", yaxis_title="调用次数")
                st.plotly_chart(fig, use_container_width=True)

            with metric_tab2:
                perf_col1, perf_col2 = st.columns(2)
                with perf_col1:
                    fig = px.line(df_agent, x="date", y="avg_response_ms",
                                 title="响应时间趋势",
                                 color_discrete_sequence=["#9b59b6"])
                    fig.add_hline(y=2000, line_dash="dash", line_color="red",
                                 annotation_text="告警阈值 2000ms")
                    fig.update_layout(margin=dict(t=40, b=10), height=280,
                                      xaxis_title="", yaxis_title="ms")
                    st.plotly_chart(fig, use_container_width=True)
                with perf_col2:
                    fig = px.line(df_agent, x="date", y="satisfaction",
                                 title="用户满意度趋势",
                                 color_discrete_sequence=["#f39c12"])
                    fig.update_layout(margin=dict(t=40, b=10), height=280,
                                      xaxis_title="", yaxis_title="评分",
                                      yaxis=dict(range=[1, 5]))
                    st.plotly_chart(fig, use_container_width=True)

            with metric_tab3:
                sec_col1, sec_col2 = st.columns(2)
                with sec_col1:
                    st.markdown("##### 🛡️ 安全检测报告")
                    report = get_security_report(selected_id)
                    if report:
                        result_emoji = "✅" if report["result"] == "passed" else "❌"
                        st.markdown(f"**检测结果**: {result_emoji} {report['result'].upper()}")
                        st.markdown(f"**通过率**: {report['pass_rate']:.0%} ({report['passed_cases']}/{report['total_cases']})")
                        st.markdown(f"**检测时间**: {report['check_time']}")
                    else:
                        st.info("暂无安全检测记录")

                with sec_col2:
                    st.markdown("##### 📜 操作日志")
                    logs = get_audit_logs(selected_id)
                    action_icons = {
                        "register": "📝", "submit": "📤", "security_check": "🛡️",
                        "approve": "✅", "reject": "❌", "online": "🚀", "offline": "⛔",
                    }
                    for log in logs[:10]:
                        icon = action_icons.get(log["action"], "📌")
                        st.markdown(f"{icon} {log['created_at'][:16]} — {log['detail']}")
    else:
        st.info("暂无在线运行的智能体")
else:
    st.warning("暂无运行数据。请先在注册中心上线智能体。")
