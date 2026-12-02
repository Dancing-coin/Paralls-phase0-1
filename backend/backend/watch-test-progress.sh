#!/usr/bin/env bash
# 监控测试进度
set -e

LOG_FILE="${1:-durations.log}"

echo "监控测试进度: $LOG_FILE"
echo "按 Ctrl+C 停止监控"
echo ""

last_line_count=0
start_time=$(date +%s)

while true; do
    if [ ! -f "$LOG_FILE" ]; then
        echo "等待日志文件生成..."
        sleep 5
        continue
    fi

    current_line_count=$(wc -l < "$LOG_FILE" 2>/dev/null || echo "0")
    passed=$(grep -c "passed" "$LOG_FILE" 2>/dev/null || echo "0")
    failed=$(grep -c "failed" "$LOG_FILE" 2>/dev/null || echo "0")

    if [ "$current_line_count" -gt "$last_line_count" ]; then
        current_time=$(date +%s)
        elapsed=$((current_time - start_time))

        clear
        echo "🔄 测试进行中... (${elapsed}s)"
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        echo "📝 日志行数: $current_line_count"
        echo "✅ 通过: $passed"
        echo "❌ 失败: $failed"
        echo ""
        echo "最近输出:"
        tail -10 "$LOG_FILE" 2>/dev/null || echo "暂无数据"

        last_line_count=$current_line_count
    fi

    # 检查是否完成
    if grep -q "passed.*in.*s" "$LOG_FILE" 2>/dev/null; then
        echo ""
        echo "✨ 测试完成！"
        tail -5 "$LOG_FILE"
        break
    fi

    sleep 10
done
