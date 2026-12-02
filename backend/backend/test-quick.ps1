# 快速测试：只跑单元测试和冒烟测试
python -m pytest -m "unit or smoke" --maxfail=5 $args
