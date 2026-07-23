import streamlit as st
import pandas as pd
import numpy as np

import io
import time
import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
from matplotlib import pyplot as plt

# ==========================================
# 1. 全局配置与安全样式
# ==========================================
st.set_page_config(
    page_title="FlightTwin & PilotGuard | SPO/RPO 航空数字孪生",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 强制 Matplotlib 使用英文/通用字体以防止中文字库缺失导致“口口”乱码
plt.rcParams['font.sans-serif'] = ['DejaVu Sans', 'Arial', 'Liberation Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')

st.markdown("""
<style>
    .main-header { font-size: 2.0rem; font-weight: 700; color: #1E3A8A; margin-bottom: 0.2rem; }
    .sub-header { font-size: 0.95rem; color: #4B5563; margin-bottom: 1.2rem; }
    .stAlert { border-radius: 8px; }
    .sidebar-title { font-size: 1.05rem; font-weight: bold; color: #1E3A8A; margin-top: 15px; }
    .metric-card { background-color: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 8px; padding: 12px; }
</style>
""", unsafe_allow_html=True)


# 数据校验函数
def validate_rpo_df(df):
    required = ["Latency_ms", "Success_Rate_Pct", "Response_Time_ms"]
    return all(col in df.columns for col in required)


def validate_ag_df(df):
    required = ["Scenario", "SPO_Baseline_Error_Pct", "AeroGuardian_Error_Pct"]
    return all(col in df.columns for col in required)


def run():
    # ==========================================
    # 2. 侧边栏导航与数据流控制
    # ==========================================
    st.sidebar.title("✈️ FlightTwin 系统导航 v2")
    page = st.sidebar.radio(
        "选择功能模块：",
        ["1. FlightTwin 数字孪生模拟器", "2. PilotGuard 认知负荷测试", "3. 实验数据与分析报告 (Conrad Research)"]
    )

    st.sidebar.markdown("---")

    # 默认数据定义（图表均映射有英文字段以适配Matplotlib）
    default_rpo_data = pd.DataFrame({
        "Latency_ms": [0, 200, 500, 800, 1000, 1500, 2000, 3000],
        "Success_Rate_Pct": [98.5, 96.0, 91.2, 84.5, 62.0, 38.5, 18.0, 5.0],
        "Response_Time_ms": [320, 510, 820, 1150, 1680, 2400, 3250, 4800]
    })

    default_aeroguardian_data = pd.DataFrame({
        "Scenario": ["Windshear Landing", "Engine Failure", "Night Obstacle", "Pilot Incapacity"],
        "Scenario_CN": ["高风切变降落", "多警报发动机故障", "夜间偏航避障", "医疗失能模拟"],
        "SPO_Baseline_Error_Pct": [32.5, 48.0, 28.0, 85.0],
        "AeroGuardian_Error_Pct": [12.0, 15.5, 8.5, 4.0]
    })

    df_rpo = default_rpo_data.copy()
    df_ag = default_aeroguardian_data.copy()

    if page == "3. 实验数据与分析报告 (Conrad Research)":
        st.sidebar.markdown('<p class="sidebar-title">📥 实验数据模板下载</p>', unsafe_allow_html=True)

        csv_tpl1 = default_rpo_data.to_csv(index=False).encode('utf-8-sig')
        st.sidebar.download_button("📄 下载 RPO 延迟测试模板 (CSV)", csv_tpl1, "template_rpo_latency.csv", "text/csv")

        csv_tpl2 = default_aeroguardian_data.to_csv(index=False).encode('utf-8-sig')
        st.sidebar.download_button("📄 下载 AeroGuardian 对比模板 (CSV)", csv_tpl2,
                                   "template_aeroguardian_performance.csv", "text/csv")

        st.sidebar.markdown('<p class="sidebar-title">📤 实验测试数据上传</p>', unsafe_allow_html=True)
        uploaded_rpo = st.sidebar.file_uploader("上传 RPO 延迟测试 CSV", type=["csv"], key="u_rpo")
        uploaded_ag = st.sidebar.file_uploader("上传 AeroGuardian 对比 CSV", type=["csv"], key="u_ag")

        if uploaded_rpo is not None:
            try:
                temp_df = pd.read_csv(uploaded_rpo)
                if validate_rpo_df(temp_df):
                    df_rpo = temp_df
                    st.sidebar.success("✅ RPO 延迟数据解析成功")
                else:
                    st.sidebar.error("❌ RPO CSV 缺少必要列")
            except Exception as e:
                st.sidebar.error(f"RPO 解析失败: {e}")

        if uploaded_ag is not None:
            try:
                temp_df = pd.read_csv(uploaded_ag)
                if validate_ag_df(temp_df):
                    df_ag = temp_df
                    if "Scenario_CN" not in df_ag.columns:
                        df_ag["Scenario_CN"] = df_ag["Scenario"]
                    st.sidebar.success("✅ AeroGuardian 数据解析成功")
                else:
                    st.sidebar.error("❌ AeroGuardian CSV 缺少必要列")
            except Exception as e:
                st.sidebar.error(f"AeroGuardian 解析失败: {e}")

    st.sidebar.markdown("---")

    # ==========================================
    # PAGE 1: FlightTwin 数字孪生模拟器
    # ==========================================
    if page == "1. FlightTwin 数字孪生模拟器":
        st.markdown('<div class="main-header">FlightTwin: SPO/RPO 动态风险数字孪生模拟器</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="sub-header">基于飞行员状态、自动化健康度、通信链路与任务环境的实时风险演算与接管决策系统</div>',
            unsafe_allow_html=True)

        st.sidebar.subheader("🎛️ 模拟器输入变量")

        st.sidebar.markdown("### 👨‍✈️ 飞行员状态")
        pilot_health = st.sidebar.slider("健康度 (%)", 0, 100, 90)
        pilot_fatigue = st.sidebar.slider("疲劳度 (%)", 0, 100, 25)
        cognitive_load_level = st.sidebar.selectbox("认知负荷等级", ["低", "中", "高", "极高"], index=1)
        cog_score = {"低": 20, "中": 45, "高": 75, "极高": 95}[cognitive_load_level]

        st.sidebar.markdown("### 🤖 自动化系统")
        auto_status = st.sidebar.selectbox("系统状态", ["正常", "部分失效", "完全失效"])
        auto_risk = {"正常": 10, "部分失效": 50, "完全失效": 95}[auto_status]

        st.sidebar.markdown("### 📡 空地通信链路 (RPO)")
        comm_status = st.sidebar.selectbox("链路状态", ["正常", "延迟较高", "严重的丢包/不稳", "通信中断"])
        comm_latency = st.sidebar.slider("通信延迟 (ms)", 0, 3000, 150, step=50)
        comm_packet_loss = st.sidebar.slider("丢包率 (%)", 0.0, 50.0, 2.0, step=0.5)
        comm_disrupted = st.sidebar.checkbox("链路完全中断", value=(comm_status == "通信中断"))
        comm_risk = 100.0 if comm_disrupted else min(100.0, (comm_latency / 20.0) + (comm_packet_loss * 2.5))

        st.sidebar.markdown("### 🌪️ 飞行环境与任务")
        weather = st.sidebar.selectbox("气象条件", ["良好", "强侧风", "雷暴/剧烈气流"])
        mission_complexity = st.sidebar.slider("任务复杂度 (1-5)", 1, 5, 2)
        env_risk = min(100.0, {"良好": 10, "强侧风": 45, "雷暴/剧烈气流": 85}[weather] * 0.7 + mission_complexity * 6)

        current_mode = st.sidebar.selectbox("运行模式",
                                            ["Dual-Pilot (双驾驶员)", "SPO (单驾驶员)", "RPO (地面远程驾驶)",
                                             "Hybrid (机上SPO+地面辅助)"])

        pilot_risk = (100 - pilot_health) * 0.3 + pilot_fatigue * 0.35 + cog_score * 0.35
        mode_weights = {
            "Dual-Pilot (双驾驶员)": {"pilot": 0.20, "auto": 0.30, "comm": 0.10, "env": 0.40},
            "SPO (单驾驶员)": {"pilot": 0.40, "auto": 0.30, "comm": 0.10, "env": 0.20},
            "RPO (地面远程驾驶)": {"pilot": 0.15, "auto": 0.25, "comm": 0.45, "env": 0.15},
            "Hybrid (机上SPO+地面辅助)": {"pilot": 0.25, "auto": 0.30, "comm": 0.25, "env": 0.20}
        }
        w = mode_weights[current_mode]
        composite_risk = (pilot_risk * w["pilot"] + auto_risk * w["auto"] + comm_risk * w["comm"] + env_risk * w["env"])
        rpo_response_loss = min(100.0, (comm_latency / 1000.0) ** 1.8 * 25 + comm_packet_loss * 1.5)

        if composite_risk < 30:
            risk_level_str, rec_level = "🟢 低风险 (LOW)", "Level 0: 常规操作"
            action_recommendation = "当前模式运行正常，系统保持被动监控状态。"
        elif composite_risk < 55:
            risk_level_str, rec_level = "🟡 中度风险 (MEDIUM)", "Level 1: 自动化强化辅助"
            action_recommendation = "建议启动自动化辅助增强（如自动航线保持、警报分级过滤）。"
        elif composite_risk < 75:
            risk_level_str, rec_level = "🟠 高风险 (HIGH)", "Level 2: 地面一对一专人协助"
            action_recommendation = "建议机上飞行员联络地面控制中心，开启地面专人辅助支持。"
        elif composite_risk < 90:
            risk_level_str, rec_level = "🔴 极高风险 (CRITICAL)", "Level 3: 地面远程控制接管 (RPO)"
            action_recommendation = "飞行员出现过载或失效风险，且通信良好，建议立即向地面移交控制权！"
        else:
            risk_level_str, rec_level = "🚨 紧急危局 (EMERGENCY)", "Level 4: 紧急自主返航"
            action_recommendation = "空地通信受阻或双重严重失效，启动应急自主安全返航程序！"

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("综合风险评分", f"{composite_risk:.1f} / 100")
        col2.metric("当前风险等级", risk_level_str)
        col3.metric("建议控制级别", rec_level)
        col4.metric("RPO 响应性能损失", f"{rpo_response_loss:.1f}%", delta=f"{comm_latency} ms 延迟")

        if composite_risk >= 75:
            st.error(f"⚠️ **安全预警**：{action_recommendation}")
        elif composite_risk >= 55:
            st.warning(f"💡 **控制建议**：{action_recommendation}")
        else:
            st.success(f"✅ **系统状态**：{action_recommendation}")

        st.markdown("---")

        st.subheader("📊 4种运行模式在当前参数下的风险对比")
        modes = ["Dual-Pilot (双驾驶员)", "SPO (单驾驶员)", "RPO (地面远程驾驶)", "Hybrid (机上SPO+地面辅助)"]
        mode_risks = [round(pilot_risk * mode_weights[m]["pilot"] + auto_risk * mode_weights[m]["auto"] +
                            comm_risk * mode_weights[m]["comm"] + env_risk * mode_weights[m]["env"], 1) for m in modes]

        df_risk = pd.DataFrame({"运行模式": ["Dual-Pilot", "SPO", "RPO", "Hybrid"], "综合风险评分": mode_risks})

        # 修正：固定 range_color=[0, 100]，避免低数值误染色为红色
        fig = px.bar(
            df_risk, x="运行模式", y="综合风险评分", color="综合风险评分",
            color_continuous_scale=["#10B981", "#F59E0B", "#EF4444"],
            range_color=[0, 100], range_y=[0, 100], text="综合风险评分"
        )
        fig.add_hline(y=75, line_dash="dash", line_color="red", annotation_text="高危阈值 (75)")
        st.plotly_chart(fig, use_container_width=True)

    # ==========================================
    # PAGE 2: PilotGuard 认知负荷测试
    # ==========================================
    elif page == "2. PilotGuard 认知负荷测试":
        st.markdown('<div class="main-header">PilotGuard: 飞行员认知负荷与反应测试</div>', unsafe_allow_html=True)
        st.markdown('<div class="sub-header">模拟多重突发警报与双任务环境，评估飞行员认知过载与疲劳指数</div>',
                    unsafe_allow_html=True)

        if "alert_state" not in st.session_state:
            st.session_state.alert_state = "idle"
            st.session_state.start_time = 0
            st.session_state.rt_list = []
            st.session_state.errors = 0
            st.session_state.tested = False

        col_left, col_right = st.columns([1, 1])

        with col_left:
            st.subheader("🎯 反应速度与突发警报测试")
            st.info("点击【启动突发警报测试】，当出现 🚨 红灯警报时，请尽快点击【按键响应】！")

            if st.button("🔴 启动突发警报测试", key="start_btn"):
                st.session_state.alert_state = "active"
                st.session_state.start_time = time.time()

            if st.session_state.alert_state == "active":
                st.error("🚨🚨 警报！TCAS 空域近距冲突！请立即响应！🚨🚨")
                if st.button("⚡ 点击响应警报", key="react_btn"):
                    rt = int((time.time() - st.session_state.start_time) * 1000)
                    st.session_state.rt_list.append(rt)
                    st.session_state.alert_state = "idle"
                    st.session_state.tested = True
                    st.success(f"响应成功！本次反应时间为：{rt} ms")

        with col_right:
            st.subheader("🧠 双任务注意力测试")
            user_ans = st.number_input("计算题：87 + 46 = ?", value=0, step=1)
            if st.button("提交答案"):
                st.session_state.tested = True
                if user_ans == 133:
                    st.success("回答正确！")
                else:
                    st.error("回答错误！")
                    st.session_state.errors += 1
            consecutive_hours = st.slider("连续工作时长 (小时)", 1.0, 12.0, 4.0, step=0.5)

        st.markdown("---")

        # 仅在有测试数据时渲染准确得分，初始状态优雅回退
        if st.session_state.tested and len(st.session_state.rt_list) > 0:
            avg_rt = np.mean(st.session_state.rt_list)
            cognitive_load_score = min(100.0, max(10.0, 30.0 + (avg_rt - 300) / 10.0 + st.session_state.errors * 20.0))
            fatigue_score = min(100.0, max(5.0, consecutive_hours * 8.5 + (avg_rt / 50.0)))
        else:
            cognitive_load_score = 25.0
            fatigue_score = min(100.0, max(5.0, consecutive_hours * 8.5))

        m1, m2, m3 = st.columns(3)
        m1.metric("Cognitive Load Score", f"{cognitive_load_score:.1f} / 100")
        m2.metric("Fatigue Score", f"{fatigue_score:.1f} / 100")
        m3.metric("系统建议", "🚨 建议地面接管" if cognitive_load_score > 80 else "✅ 状态良好")

        if cognitive_load_score > 80:
            st.error("🚨 **警告：飞行员认知极度过载！已自动触发 AeroGuardian 地面协助建议机制！**")
        elif not st.session_state.tested:
            st.info("💡 请参与左侧的警报与计算测试以获取准确的认知负荷评估。")

    # ==========================================
    # PAGE 3: Conrad Research 数据面板
    # ==========================================
    elif page == "3. 实验数据与分析报告 (Conrad Research)":
        st.markdown('<div class="main-header">Conrad Challenge 实证研究数据面板</div>', unsafe_allow_html=True)
        st.markdown('<div class="sub-header">支持侧边栏导入 CSV 测试数据，并自动渲染静态出版级图片与交互式图表</div>',
                    unsafe_allow_html=True)

        st.markdown("### 📈 核心结论一：通信延迟突破 800ms 时的失控悬崖")
        tab1, tab2 = st.tabs(["📊 动态交互视图 (基于上传/默认 CSV)", "🖼️ 论文/Pitch Deck 专用高清渲染图"])

        with tab1:
            col_c1, col_c2 = st.columns(2)
            with col_c1:
                fig_lat_succ = px.line(
                    df_rpo, x="Latency_ms", y="Success_Rate_Pct", markers=True,
                    title="通信延迟 vs RPO 操作成功率",
                    labels={"Latency_ms": "通信延迟 (ms)", "Success_Rate_Pct": "成功率 (%)"},
                    color_discrete_sequence=["#EF4444"]
                )
                fig_lat_succ.add_vline(x=800, line_dash="dash", line_color="black", annotation_text="800ms 拐点")
                st.plotly_chart(fig_lat_succ, use_container_width=True)

            with col_c2:
                fig_lat_rt = px.line(
                    df_rpo, x="Latency_ms", y="Response_Time_ms", markers=True,
                    title="通信延迟 vs 操作响应时间",
                    labels={"Latency_ms": "通信延迟 (ms)", "Response_Time_ms": "响应时间 (ms)"},
                    color_discrete_sequence=["#3B82F6"]
                )
                st.plotly_chart(fig_lat_rt, use_container_width=True)

        with tab2:
            fig1, ax1 = plt.subplots(figsize=(8, 4.5), dpi=300)
            color = '#DC2626'
            ax1.set_xlabel('Communication Latency (ms)', fontsize=10, fontweight='bold')
            ax1.set_ylabel('RPO Mission Success Rate (%)', color=color, fontsize=10, fontweight='bold')
            ax1.plot(df_rpo["Latency_ms"], df_rpo["Success_Rate_Pct"], color=color, marker='o', linewidth=2,
                     label='Success Rate')
            ax1.tick_params(axis='y', labelcolor=color)
            ax1.set_ylim(0, 105)

            ax2 = ax1.twinx()
            color = '#2563EB'
            ax2.set_ylabel('Mean Response Time (ms)', color=color, fontsize=10, fontweight='bold')
            ax2.plot(df_rpo["Latency_ms"], df_rpo["Response_Time_ms"], color=color, marker='s', linestyle='--',
                     linewidth=1.8, label='Response Time')
            ax2.tick_params(axis='y', labelcolor=color)

            ax1.axvline(x=800, color='black', linestyle='--', linewidth=1.2)
            ax1.annotate('Critical Point (>800 ms Cliff)', xy=(800, 80), xytext=(950, 85),
                         arrowprops=dict(facecolor='black', shrink=0.08, width=1, headwidth=6),
                         fontsize=9, fontweight='bold',
                         bbox=dict(boxstyle="round,pad=0.3", fc="#FEF3C7", ec="#F59E0B", lw=1))

            plt.title('Figure 1: Latency Impact on RPO Mission Success & Operator Delay', fontsize=11,
                      fontweight='bold', pad=12)
            fig1.tight_layout()

            img_buf1 = io.BytesIO()
            plt.savefig(img_buf1, format='png', dpi=300)
            st.image(img_buf1, caption="Figure 1: 基于当前 CSV 数据渲染的出版级 PNG 图片", use_container_width=True)
            plt.close(fig1)

        st.markdown("---")

        st.markdown("### 📊 核心结论二：AeroGuardian 系统的显著降错效果")
        tab3, tab4 = st.tabs(["📊 动态交互视图 (基于上传/默认 CSV)", "🖼️ 论文/Pitch Deck 专用高清渲染图"])

        with tab3:
            df_ag_melted = df_ag.melt(id_vars=["Scenario"],
                                      value_vars=["SPO_Baseline_Error_Pct", "AeroGuardian_Error_Pct"], var_name="Group",
                                      value_name="Error_Rate_Pct")
            df_ag_melted["Group"] = df_ag_melted["Group"].map({
                "SPO_Baseline_Error_Pct": "SPO 基线组 (无 AeroGuardian)",
                "AeroGuardian_Error_Pct": "AeroGuardian 介入组"
            })

            fig_bar = px.bar(
                df_ag_melted, x="Scenario", y="Error_Rate_Pct", color="Group", barmode="group",
                title="不同高压场景下 AeroGuardian 系统的降错效果",
                labels={"Scenario": "测试场景", "Error_Rate_Pct": "错误率 (%)"},
                color_discrete_map={"SPO 基线组 (无 AeroGuardian)": "#EF4444", "AeroGuardian 介入组": "#10B981"}
            )
            st.plotly_chart(fig_bar, use_container_width=True)

        with tab4:
            # 使用全英文轴标签彻底解决中文字体缺失导致“口口”方框乱码的问题
            fig2, ax = plt.subplots(figsize=(8, 4.5), dpi=300)
            x = np.arange(len(df_ag["Scenario"]))
            width = 0.35

            rects1 = ax.bar(x - width / 2, df_ag["SPO_Baseline_Error_Pct"], width,
                            label='SPO Baseline (No AeroGuardian)', color='#EF4444', alpha=0.9)
            rects2 = ax.bar(x + width / 2, df_ag["AeroGuardian_Error_Pct"], width, label='AeroGuardian Assisted Group',
                            color='#10B981', alpha=0.9)

            ax.set_ylabel('Pilot Error Rate (%)', fontsize=10, fontweight='bold')
            ax.set_title('Figure 2: Pilot Error Rate Comparison Across High-Stress Scenarios', fontsize=11,
                         fontweight='bold', pad=12)
            ax.set_xticks(x)
            ax.set_xticklabels(df_ag["Scenario"], fontsize=9)
            ax.legend(fontsize=9, frameon=True)
            ax.set_ylim(0, 100)

            for rect in rects1 + rects2:
                height = rect.get_height()
                ax.annotate(f'{height:.1f}%',
                            xy=(rect.get_x() + rect.get_width() / 2, height),
                            xytext=(0, 2), textcoords="offset points", ha='center', va='bottom', fontsize=8,
                            fontweight='bold')

            fig2.tight_layout()
            img_buf2 = io.BytesIO()
            plt.savefig(img_buf2, format='png', dpi=300)
            st.image(img_buf2, caption="Figure 2: 基于当前 CSV 数据渲染的出版级 PNG 图片", use_container_width=True)
            plt.close(fig2)

        st.markdown("---")
        with st.expander("📄 查看当前生效的原始 CSV 测试数据集"):
            c_t1, c_t2 = st.columns(2)
            with c_t1:
                st.markdown("**RPO 延迟响应测试集**")
                st.dataframe(df_rpo, use_container_width=True)
            with c_t2:
                st.markdown("**AeroGuardian 错误率对比测试集**")
                st.dataframe(df_ag, use_container_width=True)


def main():
    run()


if __name__ == "__main__":
    main()


















