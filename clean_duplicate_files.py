#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
清理Windows文件夹下重复的文件，只保留时间最新的文件
"""

import os
import sys
import argparse
import logging
from pathlib import Path
from collections import defaultdict
from datetime import datetime


def setup_logging():
    """设置日志配置"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('clean_duplicate_files.log', encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger(__name__)


def get_file_modify_time(file_path):
    """获取文件的修改时间"""
    return os.path.getmtime(file_path)


def group_similar_files(files):
    """
    将类似的文件分组
    判断逻辑：
    1. 文件名（不含扩展名）相同的文件视为类似
    2. 文件名后带有(1)、(2)等数字后缀的文件视为同一类型
    """
    import re
    
    groups = defaultdict(list)
    
    for file_path in files:
        path = Path(file_path)
        file_stem = path.stem
        
        # 移除文件名末尾的数字后缀，如 (1), (2), (1)(1) 等
        # 使用正则表达式匹配末尾的 (数字) 模式
        normalized_stem = re.sub(r'\s*\(\d+\)\s*$', '', file_stem)
        
        # 处理多次出现的数字后缀，如 (1)(1)(1)
        while True:
            new_stem = re.sub(r'\s*\(\d+\)\s*$', '', normalized_stem)
            if new_stem == normalized_stem:
                break
            normalized_stem = new_stem
        
        # 使用标准化后的文件名作为分组键
        file_key = normalized_stem
        groups[file_key].append(file_path)
    
    return groups


def get_all_files(directory):
    """获取目录下所有文件的列表"""
    all_files = []
    for root, _, files in os.walk(directory):
        for file in files:
            file_path = os.path.join(root, file)
            all_files.append(file_path)
    return all_files


def clean_duplicate_files(directory, dry_run=False):
    """
    清理重复文件，只保留最新的文件
    :param directory: 要清理的目录
    :param dry_run: 是否只预览不实际删除
    """
    logger = setup_logging()
    
    if not os.path.exists(directory):
        logger.error(f"目录不存在: {directory}")
        return
    
    logger.info(f"开始清理目录: {directory}")
    logger.info(f"预览模式: {dry_run}")
    
    # 获取所有文件
    all_files = get_all_files(directory)
    logger.info(f"找到 {len(all_files)} 个文件")
    
    # 分组类似文件
    file_groups = group_similar_files(all_files)
    logger.info(f"分为 {len(file_groups)} 组类似文件")
    
    deleted_count = 0
    total_saved_size = 0
    
    # 处理每个文件组
    for group_key, files in file_groups.items():
        if len(files) <= 1:
            # 只有一个文件，不需要处理
            continue
        
        logger.info(f"\n处理文件组: {group_key}")
        logger.info(f"该组共有 {len(files)} 个文件")
        
        # 按修改时间排序，最新的在前面
        files.sort(key=get_file_modify_time, reverse=True)
        
        # 保留第一个（最新的），删除其他
        keep_file = files[0]
        delete_files = files[1:]
        
        keep_mtime = get_file_modify_time(keep_file)
        keep_mtime_str = datetime.fromtimestamp(keep_mtime).strftime('%Y-%m-%d %H:%M:%S')
        logger.info(f"保留最新文件: {keep_file} (修改时间: {keep_mtime_str})")
        
        for file_to_delete in delete_files:
            file_size = os.path.getsize(file_to_delete)
            total_saved_size += file_size
            
            delete_mtime = get_file_modify_time(file_to_delete)
            delete_mtime_str = datetime.fromtimestamp(delete_mtime).strftime('%Y-%m-%d %H:%M:%S')
            
            if dry_run:
                logger.info(f"[预览] 将删除: {file_to_delete} (修改时间: {delete_mtime_str}, 大小: {file_size / 1024:.2f} KB)")
            else:
                try:
                    os.remove(file_to_delete)
                    logger.info(f"[已删除] {file_to_delete} (修改时间: {delete_mtime_str}, 大小: {file_size / 1024:.2f} KB)")
                    deleted_count += 1
                except Exception as e:
                    logger.error(f"删除文件失败: {file_to_delete}, 错误: {e}")
    
    logger.info(f"\n清理完成！")
    logger.info(f"共删除 {deleted_count} 个文件")
    logger.info(f"释放空间: {total_saved_size / (1024 * 1024):.2f} MB")
    if dry_run:
        logger.info("这是预览模式，没有实际删除任何文件")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='清理Windows文件夹下重复的文件，只保留时间最新的文件')
    parser.add_argument('directory', help='要清理的目录路径')
    parser.add_argument('--dry-run', '-d', action='store_true', help='只预览不实际删除文件')
    parser.add_argument('--yes', '-y', action='store_true', help='自动确认删除操作')
    
    args = parser.parse_args()
    
    # 转换为绝对路径
    directory = os.path.abspath(args.directory)
    
    # 确认提示
    print(f"即将清理目录: {directory}")
    print(f"预览模式: {args.dry_run}")
    if not args.dry_run and not args.yes:
        confirm = input("确定要删除文件吗？(y/N): ")
        if confirm.lower() != 'y':
            print("操作已取消")
            return
    
    clean_duplicate_files(directory, args.dry_run)


if __name__ == '__main__':
    main()
