import pandas as pd
import os

def inspect_csv_structure(file_path):
    # 1. 检查文件是否存在
    if not os.path.exists(file_path):
        print(f"错误：找不到文件 '{file_path}'，请确认文件路径。")
        return

    print(f"{'='*20} 开始分析 CSV 结构 {'='*20}\n")

    try:
        # 2. 尝试读取。为了兼容中文 CSV，先尝试 utf-8，失败则尝试 gbk
        try:
            # 只读取前 100 行，节省内存和时间
            df = pd.read_csv(file_path, nrows=100, encoding='utf-8')
        except UnicodeDecodeError:
            df = pd.read_csv(file_path, nrows=100, encoding='gbk')

        # 3. 输出列标题（你最关心的部分）
        print("【1. 列标题清单】:")
        headers = df.columns.tolist()
        for i, header in enumerate(headers, 1):
            print(f"  列 {i}: {header}")
        print("\n")

        # 4. 输出数据形状
        print("【2. 数据规模】:")
        # 注意：这里只读取了前100行，但我们可以通过简单方式获取总行数（可选）
        print(f"  预览行数: {df.shape[0]} (当前仅读取前100行进行结构分析)")
        print(f"  总列数: {df.shape[1]}")
        print("\n")

        # 5. 输出数据类型和缺失值情况
        print("【3. 数据类型概览】:")
        print(df.info())
        print("\n")

        # 6. 预览前 5 行数据
        print("【4. 前 5 行数据预览】:")
        print(df.head())

    except Exception as e:
        print(f"程序运行中发生错误: {e}")

# --- 使用说明 ---
# 请将下方的 'your_file.csv' 替换为你电脑上实际的文件名
if __name__ == "__main__":
    target_file = 'UserBehavior.csv' 
    inspect_csv_structure(target_file)