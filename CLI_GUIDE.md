# 🖥️ Command-Line Interface Guide

AgentJobHunt 提供完整的命令行工具，无需启动 Web 界面即可使用所有核心功能。

---

## 📋 快速开始

### 查看帮助

```bash
python cli.py --help
python cli.py scrape --help
python cli.py analyze --help
python cli.py match --help
```

---

## 🔍 命令详解

### 1. `scrape` - 抓取 LinkedIn 职位

#### 基础用法

```bash
# 抓取 10 个职位（默认）
python cli.py scrape "Software Engineer"

# 指定数量
python cli.py scrape "Backend Developer" --max-jobs 20

# 指定位置
python cli.py scrape "Data Scientist" --location "San Francisco, CA"

# 指定经验级别
python cli.py scrape "Frontend Developer" --exp-levels mid-senior

# 多个经验级别（逗号分隔）
python cli.py scrape "Full Stack Developer" --exp-levels entry,mid-senior

# 指定发布时间
python cli.py scrape "DevOps Engineer" --posted-in 24h  # 选项: 24h, week, month
```

#### 高级用法

```bash
# 显示浏览器窗口（调试用）
python cli.py scrape "Python Developer" --show-browser

# 启用表单自动填充
python cli.py scrape "ML Engineer" --enable-form-fill --show-browser

# 保存到指定文件
python cli.py scrape "Software Engineer" --max-jobs 50 -o my_jobs.json

# 详细日志
python cli.py -v scrape "Backend Developer"
```

#### 智能匹配

```bash
# 使用简历 PDF 进行智能匹配
python cli.py scrape "Software Engineer" --with-profile resume.pdf --max-jobs 20

# 使用已保存的 profile JSON
python cli.py scrape "Backend Developer" --with-profile data/profiles/John_Doe.json

# 组合所有选项
python cli.py scrape "Full Stack Developer" \
    --with-profile resume.pdf \
    --location "New York" \
    --exp-levels mid-senior \
    --max-jobs 30 \
    --enable-form-fill \
    --show-browser \
    -o matched_jobs.json
```

**输出示例（带匹配）：**
```
==================================================
TOP MATCHES
==================================================

1. Senior Backend Engineer at Google
   Match: ⭐⭐⭐⭐⭐ 4.5/5
   Location: San Francisco, CA
   Salary: $150k-$200k/year
   Reason: Strong Python and distributed systems experience aligns perfectly

2. Backend Developer at Stripe
   Match: ⭐⭐⭐⭐ 4.0/5
   Location: Remote
   Salary: $140k-$180k/year
   Reason: Excellent match for API development skills

...
```

---

### 2. `analyze` - 分析简历

```bash
# 分析简历并保存 profile
python cli.py analyze resume.pdf

# 详细输出
python cli.py -v analyze resume.pdf
```

**输出示例：**
```
==================================================
RESUME ANALYSIS
==================================================

Name: John Doe
Title: Senior Software Engineer
Experience: 5 years

Summary:
Experienced software engineer with strong background in Python,
backend development, and distributed systems. Proficient in AWS,
Docker, and Kubernetes...

Technical Skills:
- Python, Java, Go
- Django, Flask, FastAPI
- PostgreSQL, Redis, MongoDB
- AWS, Docker, Kubernetes

Languages:
- English: Native
- Mandarin: Professional

💾 Profile saved: data/profiles/John_Doe.json
```

---

### 3. `match` - 匹配已有职位

如果已经抓取了职位数据，可以用此命令查看匹配结果。

```bash
# 匹配简历与已抓取的职位
python cli.py match resume.pdf data/jobs/software_engineer_2024-10-27.json

# 使用已有 profile
python cli.py match data/profiles/John_Doe.json data/jobs/backend_developer.json
```

**注意：** 此命令只显示已有的 match scores。要获取 match scores，需要在 scrape 时使用 `--with-profile`。

---

## 📝 完整工作流示例

### Workflow 1: 快速抓取

```bash
# 1. 抓取职位
python cli.py scrape "Software Engineer" --max-jobs 20

# 2. 查看结果
cat data/jobs/software_engineer_*.json
```

### Workflow 2: 智能匹配

```bash
# 1. 分析简历
python cli.py analyze resume.pdf

# 2. 抓取并匹配
python cli.py scrape "Backend Developer" \
    --with-profile resume.pdf \
    --location "San Francisco" \
    --max-jobs 30 \
    -o matched_jobs.json

# 3. 查看 top matches
head -n 100 matched_jobs.json
```

### Workflow 3: 批量抓取多个职位

```bash
#!/bin/bash
# batch_scrape.sh

JOB_TITLES=(
    "Software Engineer"
    "Backend Developer"
    "Full Stack Developer"
    "DevOps Engineer"
)

for title in "${JOB_TITLES[@]}"; do
    echo "Scraping: $title"
    python cli.py scrape "$title" \
        --with-profile resume.pdf \
        --max-jobs 20 \
        --location "San Francisco" \
        -o "jobs_${title// /_}.json"
    sleep 60  # Rate limiting
done

echo "✅ All done!"
```

### Workflow 4: 自动化表单填充

```bash
# 启用表单填充和自动提交
# 确保 .env 中配置了：
# ENABLE_FORM_FILL=true
# AUTO_SUBMIT_FORM=false  # 建议先手动检查

python cli.py scrape "Data Scientist" \
    --with-profile resume.pdf \
    --max-jobs 10 \
    --enable-form-fill \
    --show-browser
```

---

## ⚙️ 配置说明

CLI 工具使用与 Web 界面相同的配置（`.env` 文件）：

```bash
# .env

# LLM 配置
LLM_PROVIDER=deepseek
LLM_API_KEY=your_key_here

# LinkedIn 认证
LINKEDIN_COOKIE_FILE=./config/linkedin_cookies.json

# 浏览器
LINKEDIN_HEADLESS=true  # CLI 可通过 --show-browser 覆盖

# 表单填充
ENABLE_FORM_FILL=false  # CLI 可通过 --enable-form-fill 覆盖
FORM_CONFIG_PATH=./src/forms/configs/lark_job_poster.json
AUTO_SUBMIT_FORM=false
```

---

## 🎯 参数速查

### `scrape` 命令参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `job_title` | string | 必需 | 职位关键词 |
| `--exp-levels` | string | - | 经验级别（逗号分隔） |
| `--posted-in` | choice | week | 发布时间：24h, week, month |
| `--max-jobs` | int | 10 | 最大抓取数量 |
| `--location` | string | - | 位置筛选 |
| `--with-profile` | path | - | 简历 PDF 或 profile JSON |
| `--show-browser` | flag | false | 显示浏览器窗口 |
| `--enable-form-fill` | flag | false | 启用表单填充 |
| `--output` / `-o` | path | - | 输出文件路径 |

### 经验级别选项

- `internship` - 实习
- `entry` - 入门级
- `associate` - 初级
- `mid-senior` - 中高级
- `director` - 总监
- `executive` - 高管

---

## 💡 实用技巧

### 1. Cron Job 定时抓取

```bash
# crontab -e

# 每天早上 8 点抓取新职位
0 8 * * * cd /path/to/AgentJobHunt && python cli.py scrape "Software Engineer" --with-profile resume.pdf --max-jobs 20
```

### 2. 结合 jq 处理结果

```bash
# 安装 jq: brew install jq (macOS) 或 apt install jq (Linux)

# 提取所有公司名
cat jobs.json | jq '.[].company_name'

# 筛选高匹配职位
cat jobs.json | jq '.[] | select(.match_score >= 4.0)'

# 统计职位数量
cat jobs.json | jq 'length'

# 按工资排序
cat jobs.json | jq 'sort_by(.salary)'
```

### 3. 输出到 CSV

```bash
# 安装 jq 后
cat jobs.json | jq -r '.[] | [.company_name, .job_title, .location, .salary, .match_score] | @csv' > jobs.csv
```

### 4. 通知脚本

```bash
#!/bin/bash
# notify_jobs.sh

python cli.py scrape "Software Engineer" \
    --with-profile resume.pdf \
    --max-jobs 20 \
    -o latest_jobs.json

# 发送邮件通知（需要配置 mail）
HIGH_MATCHES=$(cat latest_jobs.json | jq '[.[] | select(.match_score >= 4.0)] | length')

if [ "$HIGH_MATCHES" -gt 0 ]; then
    echo "Found $HIGH_MATCHES high-match jobs!" | mail -s "Job Alert" your@email.com
fi
```

---

## 🐛 故障排查

### 问题：找不到模块

```bash
# 确保在正确的虚拟环境中
source .venv/bin/activate

# 或使用绝对路径
/path/to/.venv/bin/python cli.py scrape "Software Engineer"
```

### 问题：LinkedIn 认证失败

```bash
# 检查 cookies 是否过期
# 重新导出 LinkedIn cookies

# 测试浏览器可见模式
python cli.py scrape "Test Job" --max-jobs 1 --show-browser
```

### 问题：LLM API 错误

```bash
# 检查 API key
echo $LLM_API_KEY

# 测试 API 连接
curl -H "Authorization: Bearer $LLM_API_KEY" https://api.deepseek.com/v1/models
```

---

## 🚀 高级用法

### Python 脚本中使用

```python
from src.scrapers.linkedin import scrape_linkedin_jobs
from src.resume import ResumeAnalyzer

# 分析简历
analyzer = ResumeAnalyzer()
profile = analyzer.analyze_resume("resume.pdf")

# 抓取并匹配
jobs = scrape_linkedin_jobs(
    job_title="Software Engineer",
    max_jobs=20,
    candidate_profile=profile.model_dump(),
    headless=True,
)

# 处理结果
for job in jobs:
    if job.match_score >= 4.0:
        print(f"High match: {job.job_title} at {job.company_name}")
        print(f"Score: {job.match_score}/5")
        print(f"Reason: {job.match_reason}\n")
```

### 自定义日志

```python
from loguru import logger

# 添加文件日志
logger.add("scraping_{time}.log", rotation="1 day")

# 然后使用 CLI
python cli.py scrape "Software Engineer"
```

---

## ✅ 完成！

现在你可以完全通过命令行使用 AgentJobHunt 的所有功能！

**常用命令回顾：**
```bash
# 快速抓取
python cli.py scrape "Software Engineer" --max-jobs 10

# 智能匹配
python cli.py scrape "Backend Developer" --with-profile resume.pdf

# 分析简历
python cli.py analyze resume.pdf

# 显示帮助
python cli.py --help
```
