.PHONY: help install sync add run clean test

# 默认指令：显示帮助信息
help:
	@echo "可用指令："
	@echo "  make install  - 初始化虚拟环境并安装所有依赖"
	@echo "  make run      - 运行应用"
	@echo "  make sync     - 根据 pyproject.toml 严格同步虚拟环境"
	@echo "  make clean    - 清理缓存和虚拟环境"

# 初始化环境并同步依赖
install:
	uv sync

# 运行主程序
dev:
	# uv run main.py
	uv run streamlit run main.py

# 运行主程序
gen-chart:
	uv run scripts/chart.py

# 严格同步依赖（更新或清理多余包）
sync:
	uv sync

# 清理构建缓存与虚拟环境
clean:
	rm -rf .venv
	rm -rf __pycache__
	uv cache clean