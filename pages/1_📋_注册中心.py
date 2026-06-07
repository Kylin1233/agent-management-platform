import streamlit as st
import uuid
from database import init_db, get_all_agents, insert_agent, insert_audit_log, update_agent_status
from mock_data import seed_database

init_db()
seed_database()

st.title("📋 智能体注册中心")
st.caption("统一接入 — 企业智能体资产管理")

# ── 新建注册 ──
with st.expander("➕ 新建智能体注册", expanded=False):
    with st.form("register_form"):
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("智能体名称 *", placeholder="例：智能客服问答Bot")
            department = st.selectbox("归属部门 *", ["营销部", "客服部", "研发部", "人力资源部", "财务部", "法务部"])
            tech_stack = st.selectbox("技术路线 *", ["Dify", "影刀AIPower", "自研高代码"])
            risk_level = st.selectbox("风险等级 *", ["低", "中", "高"])
        with col2:
            owner = st.text_input("负责人 *", placeholder="例：张明")
            agent_type = st.selectbox("智能体类型 *", ["问答型", "推荐型", "流程自动化", "生成型"])
            model_used = st.text_input("使用模型", placeholder="例：GPT-4o")
            description = st.text_area("能力描述", placeholder="简要描述该智能体的功能和用途")

        submitted = st.form_submit_button("提交注册", type="primary", use_container_width=True)
        if submitted:
            if not name or not owner:
                st.error("请填写必填项（名称和负责人）")
            else:
                agent_id = str(uuid.uuid4())
                insert_agent({
                    "id": agent_id,
                    "name": name,
                    "description": description,
                    "department": department,
                    "owner": owner,
                    "tech_stack": tech_stack,
                    "agent_type": agent_type,
                    "model_used": model_used,
                    "risk_level": risk_level,
                    "status": "draft",
                })
                insert_audit_log(agent_id, "register", owner, f"注册智能体：{name}")
                st.success(f"✅ 智能体「{name}」注册成功！状态：草稿")
                st.rerun()

# ── 筛选器 ──
st.divider()
agents = get_all_agents()

filter_col1, filter_col2, filter_col3, filter_col4 = st.columns(4)
with filter_col1:
    f_dept = st.selectbox("按部门筛选", ["全部"] + sorted(set(a["department"] for a in agents)))
with filter_col2:
    f_tech = st.selectbox("按技术栈筛选", ["全部"] + sorted(set(a["tech_stack"] for a in agents)))
with filter_col3:
    status_labels = {"全部": "全部", "draft": "草稿", "pending": "待审批", "approved": "已通过", "online": "已上线", "offline": "已下线"}
    f_status = st.selectbox("按状态筛选", list(status_labels.keys()), format_func=lambda x: status_labels[x])
with filter_col4:
    f_risk = st.selectbox("按风险等级筛选", ["全部", "高", "中", "低"])

filtered = agents
if f_dept != "全部":
    filtered = [a for a in filtered if a["department"] == f_dept]
if f_tech != "全部":
    filtered = [a for a in filtered if a["tech_stack"] == f_tech]
if f_status != "全部":
    filtered = [a for a in filtered if a["status"] == f_status]
if f_risk != "全部":
    filtered = [a for a in filtered if a["risk_level"] == f_risk]

# ── 智能体列表 ──
st.subheader(f"智能体列表（{len(filtered)} 个）")

STATUS_COLORS = {
    "draft": "gray", "pending": "orange", "approved": "blue",
    "online": "green", "offline": "red",
}
STATUS_LABELS = {
    "draft": "草稿", "pending": "待审批", "approved": "已通过",
    "online": "已上线", "offline": "已下线",
}
RISK_COLORS = {"高": "red", "中": "orange", "低": "green"}

for agent in filtered:
    status_label = STATUS_LABELS.get(agent["status"], agent["status"])
    status_color = STATUS_COLORS.get(agent["status"], "gray")
    risk_color = RISK_COLORS.get(agent["risk_level"], "gray")

    with st.container(border=True):
        top_col1, top_col2, top_col3, top_col4, top_col5 = st.columns([3, 2, 2, 2, 2])
        with top_col1:
            st.markdown(f"**{agent['name']}**")
        with top_col2:
            st.markdown(f":{status_color}[{status_label}]")
        with top_col3:
            st.markdown(f"📁 {agent['department']}")
        with top_col4:
            st.markdown(f"🔧 {agent['tech_stack']}")
        with top_col5:
            st.markdown(f":{risk_color}[风险：{agent['risk_level']}]")

        with st.expander("查看详情"):
            detail_col1, detail_col2 = st.columns(2)
            with detail_col1:
                st.markdown(f"**负责人**：{agent['owner']}")
                st.markdown(f"**类型**：{agent['agent_type']}")
                st.markdown(f"**使用模型**：{agent['model_used'] or '未填写'}")
            with detail_col2:
                st.markdown(f"**能力描述**：{agent['description'] or '暂无描述'}")
                st.markdown(f"**注册时间**：{agent['created_at']}")
                if agent.get("rejection_reason"):
                    st.error(f"**驳回原因**：{agent['rejection_reason']}")

            if agent["status"] == "draft":
                if st.button("📤 提交审批", key=f"submit_{agent['id']}"):
                    update_agent_status(agent["id"], "pending")
                    insert_audit_log(agent["id"], "submit", agent["owner"], "提交审批申请")
                    st.success("已提交审批！")
                    st.rerun()
