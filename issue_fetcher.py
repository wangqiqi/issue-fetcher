#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
用于从GitHub拉取指定仓库的所有issue内容并写入markdown文档的脚本
使用方法: python issue_fetcher.py <issue地址> [output_file]
"""

import os
import re
import sys
import json
import time
import argparse
import urllib.request
import urllib.error
from datetime import datetime

class GitHubIssueFetcher:
    def __init__(self, repo_url, output_file=None, github_token=None, state='closed'):
        # 解析仓库URL，提取owner和repo
        match = re.search(r'github\.com/([^/]+)/([^/]+)', repo_url)
        if not match:
            raise ValueError("无效的GitHub仓库URL")
        self.owner, self.repo = match.groups()
        
        # 设置issue状态
        self.state = state
        
        # 设置输出文件，如果未指定则使用默认文件名
        if output_file:
            self.output_file = output_file
        else:
            # 根据状态设置不同的默认文件名
            if state == 'all':
                self.output_file = f"{self.repo}-issue的知识整理-All.md"
            elif state == 'open':
                self.output_file = f"{self.repo}-issue的知识整理-Open.md"
            else:
                self.output_file = f"{self.repo}-issue的知识整理-Closed.md"
        
        # 设置进度保存文件
        self.progress_file = f"{self.repo}-issue_progress.json"
        
        # 设置GitHub API token（如果提供）
        self.headers = {
            "Accept": "application/vnd.github.v3+json"
        }
        if github_token:
            self.headers["Authorization"] = f"token {github_token}"
        
        # GitHub API基础URL
        self.api_base_url = f"https://api.github.com/repos/{self.owner}/{self.repo}"
        
        # 已处理的issue编号集合
        self.processed_issues = set()
        
        # 尝试加载已保存的进度
        self.load_progress()
    
    def fetch_all_issues(self):
        """获取仓库的所有issue"""
        issues = []
        page = 1
        per_page = 100  # 每页获取的issue数量
        
        while True:
            # 使用实例变量self.state代替硬编码的'closed'
            url = f"{self.api_base_url}/issues?state={self.state}&per_page={per_page}&page={page}"
            try:
                # 创建请求对象
                req = urllib.request.Request(url, headers=self.headers)
                # 发送请求
                with urllib.request.urlopen(req) as response:
                    # 读取响应内容
                    response_data = response.read().decode('utf-8')
                    page_issues = json.loads(response_data)
                    
                    if not page_issues:
                        break  # 没有更多issue了
                    
                    # 过滤掉pull request，只保留真正的issue
                    issues.extend([issue for issue in page_issues if "pull_request" not in issue])
                    
                    # 遵守GitHub API速率限制
                    remaining = int(response.getheader("X-RateLimit-Remaining", 1))
                    if remaining < 10:
                        reset_time = int(response.getheader("X-RateLimit-Reset", time.time() + 60))
                        wait_time = max(0, reset_time - time.time() + 1)
                        # 如果等待时间超过60秒，先保存当前进度
                        if wait_time > 60:
                            self.save_progress()
                        
                        # 如果等待时间超过300秒，自动退出程序
                        if wait_time > 300:
                            print(f"等待时间 {wait_time:.2f} 秒超过300秒阈值，自动退出程序...")
                            # 保存进度后退出
                            self.save_progress()
                            sys.exit(1)
                        
                        print(f"API速率限制接近，等待 {wait_time:.2f} 秒...")
                        time.sleep(wait_time)
                    
                    page += 1
            except urllib.error.URLError as e:
                print(f"获取issue时出错: {e}")
                # 出错时保存进度
                self.save_progress()
                break
            except json.JSONDecodeError as e:
                print(f"解析JSON数据时出错: {e}")
                # 出错时保存进度
                self.save_progress()
                break
        
        return issues
    
    def load_progress(self):
        """加载已保存的进度"""
        if os.path.exists(self.progress_file):
            try:
                with open(self.progress_file, 'r', encoding='utf-8') as f:
                    progress_data = json.load(f)
                    self.processed_issues = set(progress_data.get('processed_issues', []))
                    print(f"成功加载进度，已处理 {len(self.processed_issues)} 个issue")
            except Exception as e:
                print(f"加载进度失败: {e}")
    
    def save_progress(self):
        """保存当前进度"""
        try:
            progress_data = {
                'processed_issues': list(self.processed_issues),
                'timestamp': datetime.now().isoformat()
            }
            with open(self.progress_file, 'w', encoding='utf-8') as f:
                json.dump(progress_data, f, ensure_ascii=False, indent=2)
            print(f"进度已保存，当前已处理 {len(self.processed_issues)} 个issue")
        except Exception as e:
            print(f"保存进度失败: {e}")
    
    def fetch_issue_comments(self, issue_number):
        """获取指定issue的所有评论"""
        comments = []
        page = 1
        per_page = 100  # 每页获取的评论数量
        retries = 3  # 重试次数
        retry_delay = 5  # 初始重试延迟（秒）
        
        while True:
            url = f"{self.api_base_url}/issues/{issue_number}/comments?per_page={per_page}&page={page}"
            try:
                # 创建请求对象
                req = urllib.request.Request(url, headers=self.headers)
                # 发送请求
                with urllib.request.urlopen(req, timeout=30) as response:
                    # 读取响应内容
                    response_data = response.read().decode('utf-8')
                    page_comments = json.loads(response_data)
                    
                    if not page_comments:
                        break  # 没有更多评论了
                    
                    comments.extend(page_comments)
                    
                    # 遵守GitHub API速率限制
                    remaining = int(response.getheader("X-RateLimit-Remaining", 1))
                    if remaining < 10:
                        reset_time = int(response.getheader("X-RateLimit-Reset", time.time() + 60))
                        wait_time = max(0, reset_time - time.time() + 1)
                        # 如果等待时间超过60秒，先保存当前进度
                        if wait_time > 60:
                            self.save_progress()
                        
                        # 如果等待时间超过300秒，自动退出程序
                        if wait_time > 300:
                            print(f"等待时间 {wait_time:.2f} 秒超过300秒阈值，自动退出程序...")
                            # 保存进度后退出
                            self.save_progress()
                            sys.exit(1)
                        
                        print(f"API速率限制接近，等待 {wait_time:.2f} 秒...")
                        time.sleep(wait_time)
                    
                    page += 1
                    # 重置重试次数
                    retries = 3
            except urllib.error.URLError as e:
                # 处理连接错误，支持重试
                if retries > 0:
                    print(f"获取issue #{issue_number} 的评论时出错: {e}，剩余重试次数: {retries}")
                    print(f"等待 {retry_delay} 秒后重试...")
                    time.sleep(retry_delay)
                    retries -= 1
                    retry_delay *= 2  # 指数退避
                else:
                    print(f"获取issue #{issue_number} 的评论失败，已达到最大重试次数")
                    break
            except json.JSONDecodeError as e:
                print(f"解析评论JSON数据时出错: {e}")
                break
            except Exception as e:
                print(f"获取评论时发生未知错误: {e}")
                break
        
        return comments
    
    def format_issue(self, issue):
        """将issue格式化markdown格式"""
        # 获取issue编号
        issue_number = issue["number"]
        
        # 获取问题标题
        title = issue["title"].strip()
        
        # 获取提问者
        user = f"@{issue['user']['login']}"
        
        # 格式化创建时间
        created_at = datetime.strptime(issue["created_at"], "%Y-%m-%dT%H:%M:%SZ").strftime("%Y年%m月%d日")
        
        # 获取issue状态
        state = "Open" if issue["state"] == "open" else "Closed"
        
        # 构建issue markdown内容
        markdown = [
            f"## Issue #{issue_number:03d}",
            f"- 问题：{title}",
            f"- 提问者：{user}",
            f"- 创建时间：{created_at}"
        ]
        
        # 如果有标签，添加标签信息
        if issue.get("labels"):
            labels = [label["name"] for label in issue["labels"]]
            markdown.append(f"- 标签：{', '.join(labels)}")
        
        # 检查是否有关闭信息
        if issue.get("closed_at"):
            closed_at = datetime.strptime(issue["closed_at"], "%Y-%m-%dT%H:%M:%SZ").strftime("%Y年%m月%d日")
            closed_by = f"@{issue['closed_by']['login']}" if issue.get("closed_by") else "未知"
            markdown.append(f"- 关闭时间：{closed_at}")
            markdown.append(f"- 关闭者：{closed_by}")
        
        # 获取issue内容（如果有）
        if issue.get("body") and issue["body"].strip():
            # 简单处理body内容，去除过多的空行
            body = re.sub(r'\n{3,}', '\n\n', issue["body"].strip())
            markdown.append(f"\n问题描述：\n{body}")
        
        # 获取并添加评论（回答）
        comments = self.fetch_issue_comments(issue_number)
        if comments:
            markdown.append("\n## 回答与讨论")
            for i, comment in enumerate(comments, 1):
                commenter = f"@{comment['user']['login']}"
                comment_time = datetime.strptime(comment["created_at"], "%Y-%m-%dT%H:%M:%SZ").strftime("%Y年%m月%d日 %H:%M:%S")
                comment_body = re.sub(r'\n{3,}', '\n\n', comment["body"].strip()) if comment.get("body") and comment["body"].strip() else "（空评论）"
                
                markdown.append(f"\n### 回答 {i}")
                markdown.append(f"- 回答者：{commenter}")
                markdown.append(f"- 回答时间：{comment_time}")
                markdown.append(f"\n{comment_body}")
        
        # 最后添加状态
        markdown.append(f"\n状态：{state}")
        markdown.append("")  # 最后添加一个空行
        
        return "\n".join(markdown)
    
    def write_issues_to_file(self, issues):
        """将所有issue写入文件"""
        # 按issue编号降序排序
        issues.sort(key=lambda x: x["number"], reverse=True)
        
        # 创建markdown内容
        if self.state == 'all':
            title = f"# {self.repo}项目Issue知识整理（所有状态，包含回答）"
            stat_text = f"- 共拉取到 {len(issues)} 个issue"
        elif self.state == 'open':
            title = f"# {self.repo}项目Issue知识整理（Open状态，包含回答）"
            stat_text = f"- 共拉取到 {len(issues)} 个未关闭的issue"
        else:
            title = f"# {self.repo}项目Issue知识整理（Closed状态，包含回答）"
            stat_text = f"- 共拉取到 {len(issues)} 个已关闭的issue"
        
        markdown_content = [
            title,
            f"\n## 统计信息",
            stat_text,
            f"- 拉取时间：{datetime.now().strftime('%Y年%m月%d日 %H:%M:%S')}",
            f"- 仓库地址：https://github.com/{self.owner}/{self.repo}",
            f"- 注：本文件包含issue的提问内容以及所有回答和讨论",
            f"\n## 详细Issue列表\n"
        ]
        
        # 添加每个issue的内容
        total_issues = len(issues)
        print(f"正在处理 {total_issues} 个issue的内容及回答...")
        
        # 统计需要处理的新issue数量
        new_issues_count = sum(1 for issue in issues if issue['number'] not in self.processed_issues)
        print(f"其中 {new_issues_count} 个是新issue，{total_issues - new_issues_count} 个已处理过")
        
        # 遍历所有issue
        for i, issue in enumerate(issues, 1):
            issue_number = issue['number']
            
            # 如果issue已经处理过，跳过
            if issue_number in self.processed_issues:
                print(f"跳过已处理的issue #{issue_number} ({i}/{total_issues})")
                continue
            
            print(f"处理第 {i}/{total_issues} 个issue: #{issue_number}")
            try:
                # 添加issue内容到markdown
                markdown_content.append(self.format_issue(issue))
                
                # 标记为已处理
                self.processed_issues.add(issue_number)
                
                # 每处理10个issue保存一次进度
                if i % 10 == 0:
                    self.save_progress()
                    # 写入当前已处理的内容到文件
                    with open(self.output_file, "w", encoding="utf-8") as f:
                        f.write("\n".join(markdown_content))
                    print(f"已临时保存 {i} 个issue的内容到文件")
            except Exception as e:
                print(f"处理issue #{issue_number} 时出错: {e}")
                # 出错时保存进度
                self.save_progress()
                # 写入当前已处理的内容到文件
                with open(self.output_file, "w", encoding="utf-8") as f:
                    f.write("\n".join(markdown_content))
                print(f"已保存当前进度到文件")
        
        # 完成所有处理后，写入完整文件
        with open(self.output_file, "w", encoding="utf-8") as f:
            f.write("\n".join(markdown_content))
        
        # 保存最终进度
        self.save_progress()
        
        print(f"所有已关闭的issue及回答已成功写入文件：{self.output_file}")
        print(f"总共处理了 {len(self.processed_issues)} 个issue")
    
    def run(self):
        """运行整个拉取和写入流程"""
        # 根据状态显示不同的提示信息
        if self.state == 'all':
            print(f"开始拉取 {self.owner}/{self.repo} 的所有issue...")
        elif self.state == 'open':
            print(f"开始拉取 {self.owner}/{self.repo} 的所有未关闭的issue...")
        else:
            print(f"开始拉取 {self.owner}/{self.repo} 的所有已关闭的issue...")
        
        # 1. 获取所有issue
        issues = self.fetch_all_issues()
        
        if not issues:
            if self.state == 'all':
                print("未找到任何issue或拉取失败")
            elif self.state == 'open':
                print("未找到任何未关闭的issue或拉取失败")
            else:
                print("未找到任何已关闭的issue或拉取失败")
            return
        
        # 根据状态显示不同的提示信息
        if self.state == 'all':
            print(f"成功拉取到 {len(issues)} 个issue")
        elif self.state == 'open':
            print(f"成功拉取到 {len(issues)} 个未关闭的issue")
        else:
            print(f"成功拉取到 {len(issues)} 个已关闭的issue")
        
        # 2. 将issue写入文件
        self.write_issues_to_file(issues)


def main():
    # 尝试从文件读取GitHub token
    github_token_from_file = None
    token_file_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'github_key.txt')
    if os.path.exists(token_file_path):
        try:
            with open(token_file_path, 'r', encoding='utf-8') as f:
                github_token_from_file = f.read().strip()
            print("成功从github_key.txt读取API token")
        except Exception as e:
            print(f"从文件读取token失败: {e}")
    
    # 解析命令行参数
    parser = argparse.ArgumentParser(description="从GitHub拉取issue并写入markdown文档")
    parser.add_argument("repo_url", help="GitHub仓库地址")
    parser.add_argument("-o", "--output", help="输出文件路径")
    parser.add_argument("-t", "--token", help="GitHub API token")
    parser.add_argument("--state", choices=['open', 'closed', 'all'], default='closed', 
                        help="指定要拉取的issue状态（默认：closed）")
    
    args = parser.parse_args()
    
    # 优先使用命令行提供的token，如果没有则使用从文件读取的token
    github_token = args.token or github_token_from_file
    
    try:
        # 创建IssueFetcher实例并运行
        fetcher = GitHubIssueFetcher(
            repo_url=args.repo_url,
            output_file=args.output,
            github_token=github_token,
            state=args.state
        )
        fetcher.run()
    except Exception as e:
        print(f"程序执行出错: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()