
# GitHub Issue Fetcher 使用说明

## 工具简介

这个脚本用于从GitHub拉取指定仓库的issue内容（支持选择开放、已关闭或所有状态的issue），并将它们格式化为结构化的markdown文档，包含issue详情和所有回答讨论，方便查看和整理issue知识。

项目地址：[https://github.com/wangqiqi/issue-fetcher.git](https://github.com/wangqiqi/issue-fetcher.git)

## 功能特点

- 自动从GitHub仓库拉取所有已关闭的issue
- 过滤掉pull request，只保留真正的issue
- 获取每个issue的完整回答和讨论内容
- 按照issue编号降序排序
- 格式化输出issue信息，包括标题、作者、创建时间、状态等
- 支持自定义输出文件路径
- 支持使用GitHub API token（用于访问私有仓库或增加API调用限制）
- 自动遵守GitHub API速率限制
- **自动保存进度功能**：在中断后可从上次处理的位置继续
- **长时间等待自动退出**：当API等待时间超过300秒时自动退出并保存进度

## 使用方法

### 基本用法

```bash
python issue_fetcher.py <GitHub仓库地址>
```

例如：

```bash
python issue_fetcher.py https://github.com/jingyaogong/minimind
```

这将拉取minimind仓库的所有已关闭issue及其回答，并保存到当前目录下的 `minimind-issue的知识整理-Closed.md`文件中。

### 指定issue状态

```bash
python issue_fetcher.py <GitHub仓库地址> --state <状态>
```

状态参数支持：
- `open`: 只拉取开放的issue
- `closed`: 只拉取已关闭的issue（默认）
- `all`: 拉取所有状态的issue

例如：

```bash
python issue_fetcher.py https://github.com/jingyaogong/minimind --state all
```

### 指定输出文件

```bash
python issue_fetcher.py <GitHub仓库地址> -o <输出文件路径>
```

例如：

```bash
python issue_fetcher.py https://github.com/jingyaogong/minimind -o ./自定义文件名.md
```

### 使用GitHub API Token

如果需要访问私有仓库或增加API调用限制，可以提供GitHub token：

**方法一：命令行参数指定**
```bash
python issue_fetcher.py <GitHub仓库地址> -t <你的GitHub token>
```

**方法二：文件自动读取**

在项目目录下创建`github_key.txt`文件，将你的GitHub Token写入该文件，工具会自动读取使用。

### 直接运行（Linux/Mac）

```bash
./issue_fetcher.py <GitHub仓库地址>
```

## 输出格式

生成的markdown文档包含以下内容：

1. 标题和统计信息（总issue数、拉取时间、仓库地址等）
2. 详细的issue列表，每个issue包含：
   - issue编号
   - 问题标题
   - 提问者
   - 创建时间
   - 标签（如果有）
   - 关闭时间和关闭者（如果已关闭）
   - 问题描述（如果有）
   - **回答与讨论**：所有评论内容，包含评论者、评论时间和评论内容
   - 状态（Open/Closed）

### 输出文件名规则

- 当指定状态为`all`时：`{仓库名}-issue的知识整理-All.md`
- 当指定状态为`open`时：`{仓库名}-issue的知识整理-Open.md`
- 当指定状态为`closed`时：`{仓库名}-issue的知识整理-Closed.md`（默认）

## 进度保存机制

脚本具有自动的进度保存和续拉功能：

- **进度文件**：进度保存在与仓库同名的JSON文件中，格式为 `{仓库名}-issue_progress.json`
- **自动保存时机**：
  - 每处理10个issue时
  - API速率限制等待超过60秒时
  - 程序出错时
  - 程序退出前
- **自动续拉**：再次运行时会自动加载已保存的进度，跳过已处理的issue
- **长时间等待处理**：当API等待时间超过300秒时，程序会自动保存进度并退出

## 依赖项

- Python 3.x

脚本使用Python标准库，无需安装额外依赖。

## 注意事项

1. GitHub API有速率限制，如果不提供token，匿名访问每小时最多只能请求60次
2. 拉取大量issue及其评论时可能需要较长时间，请耐心等待
3. 脚本会自动遵守GitHub的API速率限制，必要时会自动等待或保存进度退出
4. 进度文件和输出文件都保存在脚本运行的当前目录
5. 如需重新开始拉取，可手动删除进度文件

## 常见问题

**Q: 为什么拉取的issue数量比实际仓库中的少？**
A: 脚本会过滤掉pull request，只保留真正的issue。GitHub API返回的结果中包含pull request，所以脚本会自动筛选。

**Q: 如何获取GitHub API Token？**
A: 可以在GitHub的个人设置页面（Settings > Developer settings > Personal access tokens > Generate new token）生成一个新的token。

**Q: 脚本支持访问私有仓库吗？**
A: 支持，但需要提供具有相应权限的GitHub API Token。

**Q: 如何重新开始拉取？**
A: 删除对应的进度文件（格式为 `{仓库名}-issue_progress.json`）后重新运行脚本即可。

**Q: 为什么脚本会在等待一段时间后自动退出？**
A: 这是为了避免长时间等待GitHub API速率限制重置。当等待时间超过300秒时，脚本会保存当前进度并退出，您可以在稍后再次运行脚本继续拉取。