import uuid
import random
from datetime import datetime, timedelta
from database import (
    init_db, insert_agent, insert_metrics, insert_audit_log,
    insert_security_report, get_all_agents,
)
from security import run_security_check

MOCK_AGENTS = [
    {"name": "营销文案生成助手", "dept": "营销部", "tech": "Dify", "type": "生成型",
     "model": "GPT-4o", "risk": "低", "owner": "张明", "desc": "根据产品信息自动生成多平台营销文案"},
    {"name": "用户画像分析Bot", "dept": "营销部", "tech": "Dify", "type": "推荐型",
     "model": "Claude-3.5", "risk": "中", "owner": "张明", "desc": "基于用户行为数据生成画像标签和人群洞察"},
    {"name": "竞品监控智能体", "dept": "营销部", "tech": "影刀AIPower", "type": "流程自动化",
     "model": "GPT-4o-mini", "risk": "低", "owner": "李芳", "desc": "自动抓取竞品价格、活动信息并生成日报"},
    {"name": "智能客服问答Bot", "dept": "客服部", "tech": "Dify", "type": "问答型",
     "model": "GPT-4o", "risk": "高", "owner": "王强", "desc": "7×24小时自动回答用户咨询，支持多轮对话"},
    {"name": "工单分类路由器", "dept": "客服部", "tech": "自研高代码", "type": "流程自动化",
     "model": "BERT-base", "risk": "中", "owner": "王强", "desc": "自动识别工单类型并路由至对应处理组"},
    {"name": "客户情绪分析Agent", "dept": "客服部", "tech": "自研高代码", "type": "推荐型",
     "model": "RoBERTa", "risk": "中", "owner": "赵丽", "desc": "实时分析客户对话情绪，预警负面情绪升级"},
    {"name": "代码审查助手", "dept": "研发部", "tech": "自研高代码", "type": "生成型",
     "model": "Claude-3.5", "risk": "低", "owner": "刘伟", "desc": "自动审查PR代码，给出改进建议"},
    {"name": "API文档生成器", "dept": "研发部", "tech": "Dify", "type": "生成型",
     "model": "GPT-4o", "risk": "低", "owner": "刘伟", "desc": "根据代码注释自动生成API文档"},
    {"name": "故障诊断智能体", "dept": "研发部", "tech": "自研高代码", "type": "问答型",
     "model": "GPT-4o", "risk": "高", "owner": "陈涛", "desc": "基于日志和监控数据自动定位故障根因"},
    {"name": "简历筛选助手", "dept": "人力资源部", "tech": "影刀AIPower", "type": "流程自动化",
     "model": "GPT-4o", "risk": "高", "owner": "孙静", "desc": "自动筛选简历并按岗位匹配度排序"},
    {"name": "面试题生成器", "dept": "人力资源部", "tech": "Dify", "type": "生成型",
     "model": "GPT-4o-mini", "risk": "低", "owner": "孙静", "desc": "根据岗位JD自动生成面试题库"},
    {"name": "员工问答Bot", "dept": "人力资源部", "tech": "Dify", "type": "问答型",
     "model": "GPT-4o-mini", "risk": "中", "owner": "周敏", "desc": "解答员工关于制度、福利、流程等常见问题"},
    {"name": "发票识别处理", "dept": "财务部", "tech": "影刀AIPower", "type": "流程自动化",
     "model": "OCR+GPT-4o", "risk": "高", "owner": "吴洋", "desc": "自动识别发票信息并录入财务系统"},
    {"name": "财务报表分析", "dept": "财务部", "tech": "自研高代码", "type": "问答型",
     "model": "GPT-4o", "risk": "高", "owner": "吴洋", "desc": "基于财务数据回答分析问题，生成可视化报告"},
    {"name": "合同审核助手", "dept": "法务部", "tech": "Dify", "type": "问答型",
     "model": "Claude-3.5", "risk": "高", "owner": "郑华", "desc": "自动审核合同条款，标记风险条款并给出修改建议"},
    {"name": "法规变更监控", "dept": "法务部", "tech": "影刀AIPower", "type": "流程自动化",
     "model": "GPT-4o-mini", "risk": "中", "owner": "郑华", "desc": "监控法律法规变更，自动推送影响评估"},
]

STATUS_DISTRIBUTION = {
    "online": 9,
    "approved": 2,
    "pending": 3,
    "draft": 1,
    "offline": 1,
}


def generate_agents() -> list[dict]:
    agents = []
    status_pool = []
    for status, count in STATUS_DISTRIBUTION.items():
        status_pool.extend([status] * count)
    random.shuffle(status_pool)

    for i, mock in enumerate(MOCK_AGENTS):
        status = status_pool[i] if i < len(status_pool) else "draft"
        agent = {
            "id": str(uuid.uuid4()),
            "name": mock["name"],
            "description": mock["desc"],
            "department": mock["dept"],
            "owner": mock["owner"],
            "tech_stack": mock["tech"],
            "agent_type": mock["type"],
            "model_used": mock["model"],
            "risk_level": mock["risk"],
            "status": status,
        }
        agents.append(agent)
    return agents


def generate_metrics(agents: list[dict], days: int = 7):
    today = datetime.now().date()
    records = []
    for agent in agents:
        if agent["status"] not in ("online", "approved", "offline"):
            continue
        base_calls = random.randint(100, 2000)
        base_error_rate = random.uniform(0.01, 0.12)
        base_response = random.uniform(200, 2500)
        base_satisfaction = random.uniform(3.2, 4.8)

        for d in range(days):
            date = today - timedelta(days=days - 1 - d)
            daily_var = random.uniform(0.7, 1.3)
            call_count = int(base_calls * daily_var)
            error_count = int(call_count * base_error_rate * random.uniform(0.5, 2.0))
            success_count = call_count - error_count
            records.append({
                "agent_id": agent["id"],
                "date": date.isoformat(),
                "call_count": call_count,
                "success_count": max(0, success_count),
                "error_count": error_count,
                "avg_response_ms": round(base_response * random.uniform(0.8, 1.4), 1),
                "token_usage": int(call_count * random.uniform(150, 800)),
                "satisfaction": round(min(5.0, base_satisfaction * random.uniform(0.9, 1.05)), 1),
            })
    return records


def generate_security_reports(agents: list[dict]):
    reports = []
    for agent in agents:
        if agent["status"] in ("draft",):
            continue
        report = run_security_check(agent["risk_level"], seed=hash(agent["id"]))
        report["agent_id"] = agent["id"]
        reports.append(report)
    return reports


def generate_audit_logs(agents: list[dict]):
    status_actions = {
        "draft": [("register", "业务负责人", "创建智能体注册信息")],
        "pending": [
            ("register", "业务负责人", "创建智能体注册信息"),
            ("submit", "业务负责人", "提交审批申请"),
            ("security_check", "系统", "自动执行安全检测"),
        ],
        "approved": [
            ("register", "业务负责人", "创建智能体注册信息"),
            ("submit", "业务负责人", "提交审批申请"),
            ("security_check", "系统", "自动执行安全检测"),
            ("approve", "安全审核员", "审批通过"),
        ],
        "online": [
            ("register", "业务负责人", "创建智能体注册信息"),
            ("submit", "业务负责人", "提交审批申请"),
            ("security_check", "系统", "自动执行安全检测"),
            ("approve", "安全审核员", "审批通过"),
            ("online", "平台管理员", "正式上线发布"),
        ],
        "offline": [
            ("register", "业务负责人", "创建智能体注册信息"),
            ("submit", "业务负责人", "提交审批申请"),
            ("security_check", "系统", "自动执行安全检测"),
            ("approve", "安全审核员", "审批通过"),
            ("online", "平台管理员", "正式上线发布"),
            ("offline", "平台管理员", "因异常率过高执行下线"),
        ],
    }
    for agent in agents:
        actions = status_actions.get(agent["status"], [])
        for action, operator, detail in actions:
            insert_audit_log(agent["id"], action, operator, detail)


def seed_database():
    """初始化数据库并填充模拟数据。"""
    if get_all_agents():
        return

    agents = generate_agents()
    for a in agents:
        insert_agent(a)

    metrics = generate_metrics(agents)
    insert_metrics(metrics)

    reports = generate_security_reports(agents)
    for r in reports:
        insert_security_report(r)

    generate_audit_logs(agents)


if __name__ == "__main__":
    init_db()
    seed_database()
    print(f"Done: {len(MOCK_AGENTS)} agents seeded.")
