import streamlit as st
import pandas as pd
import numpy as np

def main():

    # 1. 页面基本配置
    st.set_page_config(
        page_title="Streamlit 简单 Demo",
        page_icon="🚀",
        layout="centered"
    )

    # 2. 标题与说明
    st.title("🚀 我的第一个 Streamlit 应用")
    st.write("这是一个简单的交互式数据分析 Demo。")

    # 3. 侧边栏交互组件
    st.sidebar.header("参数配置")
    name = st.sidebar.text_input("请输入你的名字", value="朋友")
    chart_type = st.sidebar.selectbox("选择图表类型", ["折线图", "柱状图"])
    data_points = st.sidebar.slider("选择数据点数量", min_value=10, max_value=100, value=30)

    # 欢迎语
    st.subheader(f"你好，{name}！ 👋")

    # 4. 动态生成模拟数据
    np.random.seed(42)
    chart_data = pd.DataFrame(
        np.random.randn(data_points, 2),
        columns=['数据 A', '数据 B']
    )

    # 5. 根据侧边栏选择渲染图表
    st.markdown("### 数据可视化")
    if chart_type == "折线图":
        st.line_chart(chart_data)
    else:
        st.bar_chart(chart_data)

    # 6. 折叠面板：查看原始数据
    with st.expander("点击查看/隐藏原始数据表格"):
        st.dataframe(chart_data)

    # 7. 互动按钮与提示
    if st.button("🎉 成功按钮"):
        st.balloons()  # 触发气球动画
        st.success("恭喜你！运行成功了！")


if __name__ == "__main__":
    main()





#     qacbud-vizhUh-kuxxe3













